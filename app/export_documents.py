"""Pure PDF/QR/ZIP rendering, independent of authentication and database."""
import hashlib
import io
import json
import re
import os
from pathlib import Path
from functools import lru_cache
from threading import Lock
import zipfile
from xml.sax.saxutils import escape
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont
import qrcode
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, A5, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as PDFImage, PageBreak, KeepTogether, Table, TableStyle

GREEN = colors.HexColor('#405E13')
LIME = colors.HexColor('#94C11F')
INK = colors.HexColor('#26351A')
STATES = {'published':'Veröffentlicht', 'archived':'Archiviert', 'withdrawn':'Zurückgezogen', 'draft':'Entwurf', 'review':'In Prüfung', 'approved':'Freigegeben'}
EXT = {'image/jpeg':'jpg', 'image/png':'png', 'image/webp':'webp', 'video/mp4':'mp4', 'video/webm':'webm', 'audio/mp4':'m4a', 'audio/mpeg':'mp3', 'audio/wav':'wav', 'audio/ogg':'ogg', 'audio/webm':'webm'}

def qr_png(url):
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=4)
    qr.add_data(url); qr.make(fit=True)
    out = io.BytesIO(); qr.make_image(fill_color='black', back_color='white').save(out, format='PNG')
    return out.getvalue()

def annotated_image(data, markers):
    """Draw revision-specific overlays on an export copy, never on stored bytes."""
    with Image.open(io.BytesIO(data)) as original:
        original.thumbnail((1500, 1500))
        im = original.convert('RGB')
    d = ImageDraw.Draw(im); w,h=im.size; k=max(5, round(min(w,h)*.035)); stroke=max(2,k//5); red='#9b241a'
    for marker in markers:
        x=marker['x']*w/100; y=marker['y']*h/100
        if marker['kind']=='circle':
            d.ellipse((x-k,y-k,x+k,y+k),outline=red,width=stroke)
        elif marker['kind']=='arrow':
            # Match the browser's arrow direction at the top and left edges.
            arm=min(w,h)*.035
            dx=-arm if x < 3*arm else arm
            dy=-arm if y < 3*arm else arm
            d.line((x-2*dx,y-2*dy,x,y),fill=red,width=stroke)
            d.line((x-dx,y,x,y,x,y-dy),fill=red,width=stroke)
        else:
            d.ellipse((x-k,y-k,x+k,y+k),fill='#405E13',outline='white',width=stroke)
            font=ImageFont.load_default(size=max(9,int(k*1.25)))
            d.text((x,y),str(marker['number']),font=font,fill='white',anchor='mm')
    out=io.BytesIO(); im.save(out,format='JPEG',quality=85); return out.getvalue(),w,h

class PDFCharacterError(ValueError):
    pass

class PDFFontError(RuntimeError):
    pass

REGULAR='WorkAssistSans'
BOLD='WorkAssistSans-Bold'
_font_lock=Lock()

@lru_cache(maxsize=1)
def _register_fonts():
    # Installed by the container OS package, never downloaded at runtime.
    folder=Path(os.getenv('WORKASSIST_PDF_FONT_DIR','/usr/share/fonts/truetype/dejavu'))
    try:
        for name,filename in ((REGULAR,'DejaVuSans.ttf'),(BOLD,'DejaVuSans-Bold.ttf')):
            pdfmetrics.registerFont(TTFont(name,str(folder/filename)))
        pdfmetrics.registerFontFamily(REGULAR,normal=REGULAR,bold=BOLD,italic=REGULAR,boldItalic=BOLD)
    except (OSError,ValueError,RuntimeError) as exc:
        raise PDFFontError('Lokale PDF-Schrift fehlt oder ist ungültig.') from exc
    except Exception as exc:
        raise PDFFontError('Lokale PDF-Schrift konnte nicht geladen werden.') from exc
    return tuple(pdfmetrics.getFont(name).face.charToGlyph for name in (REGULAR,BOLD))

def ensure_fonts():
    with _font_lock:
        return _register_fonts()

def checked_text(value):
    text=str(value).replace('\r\n','\n').replace('\r','\n').replace('\t',' ')
    maps=ensure_fonts()
    unsupported=sorted({ord(ch) for ch in text if ch!='\n' and (ord(ch)<32 or not all(m.get(ord(ch),0) for m in maps))})
    if unsupported:
        codes=', '.join(f'U+{n:04X}' for n in unsupported[:8])
        raise PDFCharacterError(f'PDF kann diese Zeichen nicht zuverlässig darstellen: {codes}. Bitte Redaktion kontaktieren.')
    return text

def safe_text(s):
    return escape(checked_text(s)).replace('\n','<br/>')

def formatted_text(s):
    # Only the formatting supported by the Studio; no arbitrary markup.
    return re.sub(r'\*\*([^*\n]+)\*\*',r'<b>\1</b>',safe_text(s))

def label_pdf(snapshot,url,read_asset):
    """One physical A5 page: fixed QR area and bounded title. No overflow."""
    ensure_fonts()
    out=io.BytesIO(); w,h=landscape(A5); pad=32; width=w-2*pad
    c=snapshot['content']; canvas=pdfcanvas.Canvas(out,pagesize=(w,h))
    title=' '.join(checked_text(c['title']).split())
    canvas.setTitle(title); canvas.setAuthor('WorkAssist')
    canvas.setFillColor(LIME);canvas.rect(0,h-12,w,12,fill=1,stroke=0)
    canvas.setFillColor(GREEN);canvas.setFont(BOLD,11);canvas.drawString(pad,h-30,'WorkAssist | Arbeitsplatzetikett')
    # Maximum height 116pt; prefer full title with no truncation. In the rare
    # case of overflow, label the shortened title explicitly and retain code.
    def make_title(value,size):
        style=ParagraphStyle('LabelTitle',fontName=BOLD,fontSize=size,leading=size*1.22,textColor=INK,splitLongWords=True)
        para=Paragraph(escape(value),style); _,height=para.wrap(width,116)
        return para,height
    for size in (20,18,16,14,12):
        para,height=make_title(title,size)
        if height<=116: break
    else:
        short=title
        while short:
            short=short[:-1].rstrip();para,height=make_title(short+' … (gekürzt)',12)
            if height<=116: break
    para.drawOn(canvas,pad,h-43-height)
    # The complete instruction number remains present, even if the title is shortened.
    code=' '.join(checked_text(snapshot['code']).split())
    meta=Paragraph(safe_text(f"{code} | Revision {snapshot['number']} | {STATES.get(snapshot['state'],snapshot['state'])}"),ParagraphStyle('LabelMeta',fontName=REGULAR,fontSize=10,leading=13,textColor=GREEN))
    _,mh=meta.wrap(width,39);meta.drawOn(canvas,pad,h-170-mh)
    # QR has a fixed physical size and a white quiet zone; it never shrinks for text.
    from reportlab.lib.utils import ImageReader
    qr_size=128; y=65
    canvas.drawImage(ImageReader(io.BytesIO(qr_png(url))),pad,y,qr_size,qr_size)
    first_image=next((m for m in c['steps'][0].get('media',[]) if m['asset']['kind']=='image'),None)
    if first_image:
        pic,iw,ih=annotated_image(read_asset(first_image['asset_id']),[])
        scale=min(230/iw,qr_size/ih)
        canvas.drawImage(ImageReader(io.BytesIO(pic)),pad+qr_size+24,y+(qr_size-ih*scale)/2,iw*scale,ih*scale)
    canvas.setFillColor(GREEN);canvas.setFont(REGULAR,10)
    canvas.drawString(pad,49,'QR-Code: aktuelle Anleitung öffnen (Anmeldung erforderlich).')
    canvas.setStrokeColor(LIME);canvas.line(pad,33,w-pad,33)
    canvas.setFont(REGULAR,9);canvas.setFillColor(INK)
    canvas.drawString(pad,20,'Gültigkeit vor Arbeitsbeginn digital prüfen.')
    canvas.drawRightString(w-pad,20,'Seite 1')
    canvas.showPage();canvas.save();return out.getvalue()

def document_pdf(snapshot, url, read_asset, language='simple', layout='full'):
    ensure_fonts()
    if layout=='label': return label_pdf(snapshot,url,read_asset)
    out=io.BytesIO(); c=snapshot['content']; visual=layout=='visual'; label=False
    pagesize=A4
    size=17 if visual else 12
    styles={
      'title':ParagraphStyle('Title',fontName=BOLD,fontSize=24,leading=29,textColor=INK,spaceAfter=10),
      'body':ParagraphStyle('Body',fontName=REGULAR,fontSize=size,leading=size*1.35,textColor=INK,spaceAfter=7),
      'small':ParagraphStyle('Small',fontName=REGULAR,fontSize=10,leading=14,textColor=GREEN,spaceAfter=5),
      'step':ParagraphStyle('Step',fontName=BOLD,fontSize=20 if visual else 15,leading=25 if visual else 20,textColor=GREEN,spaceBefore=11,spaceAfter=7,keepWithNext=True),
      'warning':ParagraphStyle('Warning',fontName=BOLD,fontSize=12,leading=16,textColor=colors.HexColor('#8b251a'),spaceAfter=8),
    }
    def p(s,style='body',formatted=False): return Paragraph(formatted_text(s) if formatted else safe_text(s),styles[style])
    d=SimpleDocTemplate(out,pagesize=pagesize,leftMargin=32,rightMargin=32,topMargin=46,bottomMargin=43,title=c['title'],author='WorkAssist')
    current=snapshot['current']; status=STATES.get(snapshot['state'],snapshot['state'])
    def decorate(canvas,doc):
        w,h=pagesize; canvas.setFillColor(LIME);canvas.rect(0,h-12,w,12,fill=1,stroke=0)
        canvas.setFont(BOLD,11);canvas.setFillColor(GREEN);canvas.drawString(32,h-30,'WorkAssist | Arbeitsanleitung')
        canvas.setStrokeColor(LIME);canvas.line(32,33,w-32,33);canvas.setFont(REGULAR,9);canvas.setFillColor(INK)
        canvas.drawString(32,20,f"Revision {snapshot['number']} | {status} | Gültigkeit digital prüfen")
        canvas.drawRightString(w-32,20,f'Seite {doc.page}')
        if not current:
            canvas.setFont(BOLD,9);canvas.setFillColor(colors.HexColor('#8b251a'));canvas.drawRightString(w-32,h-30,'NICHT ZUR AUSFÜHRUNG')
    story=[p(c['title'],'title'),p(f"{snapshot['code']} | Revision {snapshot['number']} | {status}",'small')]
    if not label:
        story.append(p(f"Arbeitsbereich / Kategorie: {c['category']} | Versionsstatus vom {snapshot['updated'][:10]} (UTC)",'small'))
    if not current: story.append(p('Historischer oder ungültiger Stand. Nicht zur Arbeitsausführung verwenden.','warning'))
    story.append(p('Vor Arbeitsbeginn die aktuelle digitale Anleitung prüfen.','small'))
    qr=PDFImage(io.BytesIO(qr_png(url)),width=92,height=92);qr.hAlign='LEFT'
    story.append(qr)
    story.append(p('QR-Code: aktuelle Anleitung öffnen (Anmeldung erforderlich).','small'))
    if not label:
        story.extend([p('Materialien und Werkzeuge','step')]+[p('• '+x) for x in c['materials']] if c['materials'] else [p('Keine Materialien oder Werkzeuge angegeben.','small')])
        for n,st in enumerate(c['steps'],1):
            if visual: story.append(PageBreak())
            kind={'check':'Kontrolle','safety':'Sicherheitshinweis'}.get(st['kind'],'Arbeitsschritt')
            step_items=[p(f'{n} / {len(c["steps"])} | {kind}','step')]
            step_items.append(p(st['simple'] if language=='simple' else st['title'],'body'))
            if language=='normal' and st.get('text'): step_items.append(p(st['text'],formatted=True))
            if st.get('art','none')!='none' and not st.get('media'): step_items.append(p('Beispielillustration: '+{'box':'Schachtel','screws':'Schrauben','closed':'Geschlossene Schachtel'}.get(st['art'],'Siehe digital'),'small'))
            for m in st.get('media',[]):
                a=m['asset']; description=m['description']
                if a['kind']=='image':
                    pic,w,h=annotated_image(read_asset(a['id']),m['markers'])
                    scale=min(d.width/w,(330 if visual else 230)/h)
                    img=PDFImage(io.BytesIO(pic),width=w*scale,height=h*scale);img.hAlign='LEFT';step_items.extend([img,p(description,'small')])
                else: step_items.append(p(('Video' if a['kind']=='video' else 'Audio')+' – digital öffnen: '+description,'small'))
            if st['kind']=='check': step_items.append(p('Bei Abweichung: prüfen und bei Bedarf Betreuungsperson fragen.','small'))
            story.append(KeepTogether(step_items))
    d.build(story,onFirstPage=decorate,onLaterPages=decorate)
    return out.getvalue()

def archive_zip(snapshot, url, media, read_asset, output):
    """Machine-readable copy, excluding accounts, credentials and execution data."""
    manifest={'schema':'workassist.instruction-export/1','exported_at':datetime.now(timezone.utc).isoformat(),
              'instruction':snapshot,'current_url':url,'assets':[]}
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED) as z:
        for asset in media:
            data=read_asset(asset['id']); path=f"media/{asset['id']}.{EXT.get(asset['mime'],'bin')}"
            z.writestr(path,data); manifest['assets'].append({**asset,'path':path,'sha256':hashlib.sha256(data).hexdigest()})
        z.writestr('instruction.json',json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf-8'))
        z.writestr('README.txt','WorkAssist Datenexport. Kein Importformat und kein Datenbankbackup.\nGültigkeit der Arbeitsanleitung vor Benutzung digital prüfen.\n')
    output.seek(0)

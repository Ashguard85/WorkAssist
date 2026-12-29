"""Authenticated, scoped exports. Registration explicitly supplies the existing core."""

import os
import tempfile
from threading import BoundedSemaphore
from urllib.parse import urlsplit
from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import select
from app.export_documents import (
    qr_png,
    document_pdf,
    archive_zip,
    PDFCharacterError,
    PDFFontError,
)

slots = BoundedSemaphore(2)
MAX_ARCHIVE = 128 * 1024 * 1024
MAX_PDF_IMAGES = 120
MAX_PDF_BYTES = 96 * 1024 * 1024


def public_url(instruction_id):
    base = os.environ.get("PUBLIC_BASE_URL", "").strip().rstrip("/")
    try:
        p = urlsplit(base)
        valid = (
            len(base) <= 250
            and p.scheme in ("http", "https")
            and bool(p.hostname)
            and p.username is None
            and p.password is None
            and not p.path
            and not p.query
            and not p.fragment
            and not any(ch.isspace() for ch in base)
            and "\\" not in base
        )
        _ = p.port
        if not valid:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            503,
            "PUBLIC_BASE_URL für QR-Codes konfigurieren (vollständige Serveradresse ohne Pfad).",
        )
    return f"{base}/#anleitung={UUID(instruction_id)}"


def register_exports(app, core):
    router = APIRouter(prefix="/api/v1", tags=["Export"])
    editorial = core.require("editor", "reviewer")

    def load(c, v, u):
        version = core.must(core.row(c, core.versions, core.versions.c.id == v))
        parent = core.must(
            core.row(
                c,
                core.instructions,
                core.instructions.c.id == version["instruction_id"],
            )
        )
        core.check_scope(c, u, parent["id"])
        core.biz.check_daily_exports(c, core, u)
        # A published revision must also be structurally valid. Historical export is explicitly marked.
        if version["state"] not in ("published", "archived", "withdrawn"):
            raise HTTPException(
                409, "Nur veröffentlichte oder historische Revisionen exportieren."
            )
        data = core.publication_content(version, parent)
        core.validate_media(c, data)
        core.check_media_scope(c, data, core.instruction_group(c, parent["id"]))
        result = core.versionout(version, parent["code"], c)
        # Use validated, normalized data; legacy revisions may lack optional defaults.
        for normalized, original in zip(data["steps"], result["content"]["steps"]):
            for m, old in zip(normalized["media"], original.get("media", [])):
                m["asset"] = old["asset"]
        result["content"] = data
        is_current = version["state"] == "published" and parent["published"] == v
        snapshot = {
            k: result[k]
            for k in (
                "id",
                "instruction_id",
                "number",
                "state",
                "code",
                "updated",
                "content",
            )
        }
        snapshot["current"] = is_current
        media = {}
        for st in snapshot["content"]["steps"]:
            for m in st.get("media", []):
                a = m["asset"]
                media[a["id"]] = a
        return snapshot, list(media.values())

    def read_asset(c, i):
        return bytes(
            c.execute(
                select(core.assets.c.data).where(core.assets.c.id == i)
            ).scalar_one()
        )

    def attachment(content, mime, name):
        return Response(
            content,
            media_type=mime,
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )

    @router.get("/versions/{v}/export/qr")
    def qr(v: UUID, request: Request, u=Depends(editorial)):
        with core.engine.connect() as c:
            snapshot, _ = load(c, str(v), u)
            if not snapshot["current"]:
                raise HTTPException(
                    409,
                    "QR-Code nur für die aktuell veröffentlichte Anleitung erstellen.",
                )
            data = qr_png(public_url(snapshot["instruction_id"]))
        core.biz.export_check(
            core, u, request, v, snapshot["instruction_id"], "qr", len(data)
        )
        return attachment(
            data, "image/png", f'workassist-{snapshot["instruction_id"]}-qr.png'
        )

    @router.get("/versions/{v}/export/pdf")
    def pdf(
        v: UUID,
        request: Request,
        language: Literal["simple", "normal"] = "simple",
        layout: Literal["full", "visual", "label"] = "full",
        u=Depends(editorial),
    ):
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Zu viele Exporte. Bitte später erneut versuchen.")
        try:
            with core.engine.connect() as c:
                snapshot, media = load(c, str(v), u)
                if layout == "label" and not snapshot["current"]:
                    raise HTTPException(
                        409,
                        "Etikett nur für die aktuell veröffentlichte Anleitung erstellen.",
                    )
                imgs = [a for a in media if a["kind"] == "image"]
                count = sum(
                    1
                    for s in snapshot["content"]["steps"]
                    for m in s.get("media", [])
                    if m["asset"]["kind"] == "image"
                )
                if layout != "label" and (
                    count > MAX_PDF_IMAGES
                    or sum(a["size"] for a in imgs) > MAX_PDF_BYTES
                ):
                    raise HTTPException(
                        413,
                        "Zu viele Bilder für einen PDF-Export. Bitte IT kontaktieren.",
                    )
                try:
                    data = document_pdf(
                        snapshot,
                        public_url(snapshot["instruction_id"]),
                        lambda i: read_asset(c, i),
                        language,
                        layout,
                    )
                except PDFCharacterError as exc:
                    raise HTTPException(422, str(exc)) from exc
                except PDFFontError as exc:
                    raise HTTPException(503, str(exc)) from exc
            core.biz.export_check(
                core, u, request, v, snapshot["instruction_id"], "pdf", len(data)
            )
            return attachment(
                data, "application/pdf", f"workassist-{v}-{layout}-{language}.pdf"
            )
        finally:
            slots.release()

    @router.get("/versions/{v}/export/zip")
    def zip_export(v: UUID, request: Request, u=Depends(editorial)):
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Zu viele Exporte. Bitte später erneut versuchen.")
        out = None
        try:
            with core.engine.connect() as c:
                snapshot, media = load(c, str(v), u)
                if sum(a["size"] for a in media) > MAX_ARCHIVE:
                    raise HTTPException(
                        413, "Datenpaket zu gross (max. 128 MiB Medien)."
                    )
                out = tempfile.TemporaryFile()
                archive_zip(
                    snapshot,
                    public_url(snapshot["instruction_id"]),
                    media,
                    lambda i: read_asset(c, i),
                    out,
                )
            out.seek(0, 2)
            core.biz.export_check(
                core, u, request, v, snapshot["instruction_id"], "zip", out.tell()
            )
            out.seek(0)

            def chunks():
                try:
                    while part := out.read(256 * 1024):
                        yield part
                finally:
                    out.close()

            return StreamingResponse(
                chunks(),
                media_type="application/zip",
                headers={
                    "Content-Disposition": f'attachment; filename="workassist-{v}.zip"'
                },
            )
        except BaseException:
            if out:
                out.close()
            raise
        finally:
            slots.release()

    app.include_router(router)

"""Read-only database consistency audit. Run: python -m app.integrity_audit.
No repairs, no output of credentials, media, usernames, or instruction text.
"""
import json
from sqlalchemy import select, func
from app import db as d


def audit_database(c):
    def count(q):
        return c.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    def missing(left, field, right, key):
        return count(select(field).select_from(left.outerjoin(right,field==key)).where(field.is_not(None),key.is_(None)))
    relations=[
        ('session_user',d.sessions,d.sessions.c.uid,d.users,d.users.c.id),
        ('version_instruction',d.versions,d.versions.c.instruction_id,d.instructions,d.instructions.c.id),
        ('version_author',d.versions,d.versions.c.author,d.users,d.users.c.id),
        ('version_reviewer',d.versions,d.versions.c.reviewer,d.users,d.users.c.id),
        ('media_author',d.assets,d.assets.c.author,d.users,d.users.c.id),
        ('group_site',d.groups,d.groups.c.site_id,d.sites,d.sites.c.id),
        ('member_user',d.members,d.members.c.user_id,d.users,d.users.c.id),
        ('member_group',d.members,d.members.c.group_id,d.groups,d.groups.c.id),
        ('scope_instruction',d.scopes,d.scopes.c.instruction_id,d.instructions,d.instructions.c.id),
        ('scope_group',d.scopes,d.scopes.c.group_id,d.groups,d.groups.c.id),
        ('instruction_without_scope',d.instructions,d.instructions.c.id,d.scopes,d.scopes.c.instruction_id),
        ('media_scope_asset',d.media_scopes,d.media_scopes.c.asset_id,d.assets,d.assets.c.id),
        ('media_scope_group',d.media_scopes,d.media_scopes.c.group_id,d.groups,d.groups.c.id),
        ('media_without_scope',d.assets,d.assets.c.id,d.media_scopes,d.media_scopes.c.asset_id),
        ('profile_link_user',d.profile_links,d.profile_links.c.user_id,d.users,d.users.c.id),
        ('profile_link_profile',d.profile_links,d.profile_links.c.profile_id,d.profiles,d.profiles.c.id),
        ('device_user',d.devices,d.devices.c.user_id,d.users,d.users.c.id),
        ('resource_group',d.catalog,d.catalog.c.group_id,d.groups,d.groups.c.id),
        ('checksum_without_media',d.media_integrity,d.media_integrity.c.asset_id,d.assets,d.assets.c.id),
    ]
    findings={name:missing(left,field,right,key) for name,left,field,right,key in relations}
    parent=d.instructions; v=d.versions; a=d.assets; h=d.media_integrity
    findings['publication_pointer']=count(select(parent.c.id).outerjoin(v,parent.c.published==v.c.id).where(parent.c.published.is_not(None),(v.c.id.is_(None)) | (v.c.instruction_id!=parent.c.id) | (v.c.state!='published')))
    findings['published_without_pointer']=count(select(v.c.id).outerjoin(parent,v.c.instruction_id==parent.c.id).where(v.c.state=='published',(parent.c.published.is_(None))|(parent.c.published!=v.c.id)))
    findings['media_bytes']=count(select(a.c.id).outerjoin(h,a.c.id==h.c.asset_id).where((h.c.asset_id.is_(None))|(a.c.size<=0)|(func.length(a.c.data)!=a.c.size)|(d.hash_expression(c,a.c.data)!=h.c.sha256)))
    scope=dict(c.execute(select(d.scopes.c.instruction_id,d.scopes.c.group_id)).all())
    available=dict(c.execute(select(d.media_scopes.c.asset_id,d.media_scopes.c.group_id).join(a,a.c.id==d.media_scopes.c.asset_id)).all())
    findings['invalid_revision_json']=0;findings['revision_media_reference']=0
    # Historical revisions included: report rather than mutate.
    for r in c.execute(select(v.c.instruction_id,v.c.content)):
        try:
            content=json.loads(r.content)
            refs=[m['asset_id'] for st in content['steps'] for m in st.get('media',[])]
            if any(not isinstance(i,str) for i in refs): raise ValueError('invalid media ref')
        except (ValueError,TypeError,KeyError,AttributeError):
            findings['invalid_revision_json']+=1
            continue
        if any(i not in available or available[i]!=scope.get(r.instruction_id) for i in refs): findings['revision_media_reference']+=1
    return findings


def main():
    with d.engine.connect() as c:
        if c.dialect.name=='postgresql':
            c=c.execution_options(isolation_level='REPEATABLE READ')
            c.exec_driver_sql('SET TRANSACTION READ ONLY')
        else:
            c.exec_driver_sql('BEGIN')
        findings=audit_database(c)
    print(json.dumps(findings,indent=2,sort_keys=True))
    print('Integritätsprüfung:', 'FEHLER' if any(findings.values()) else 'OK')
    return int(any(findings.values()))

if __name__=='__main__':
    raise SystemExit(main())

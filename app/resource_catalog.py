"""Group-scoped resource catalog. Published instructions retain copied text snapshots."""
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Table, Column, String, Boolean, ForeignKey, UniqueConstraint, select, insert, update
from sqlalchemy.exc import IntegrityError

class ResourceFields(BaseModel):
    kind:Literal['material','tool']
    name:str=Field(min_length=1,max_length=160)
    unit:str=Field(default='',max_length=40)
    reference:str=Field(default='',max_length=80)
    active:bool=True

class NewResource(ResourceFields):
    group_id:str


def register_resources(app,core):
    # Additive table only, no existing rows or columns changed.
    catalog=Table('resource_catalog',core.md,
        Column('id',String(36),primary_key=True),
        Column('group_id',String(36),ForeignKey('workgroups.id'),nullable=False,index=True),
        Column('kind',String(12),nullable=False),Column('name',String(160),nullable=False),
        Column('unit',String(40),nullable=False),Column('reference',String(80),nullable=False),
        Column('active',Boolean,nullable=False),
        UniqueConstraint('group_id','kind','name'))
    router=APIRouter(prefix='/api/v1',tags=['Material und Werkzeuge'])
    def values(p):
        return {**p.model_dump(exclude={'group_id'}),'name':core.nonblank(p.name),'unit':p.unit.strip(),'reference':p.reference.strip()}
    @router.get('/resources')
    def get_resources(u=Depends(core.require('editor','reviewer'))):
        with core.engine.connect() as c:
            return [dict(r) for r in c.execute(select(catalog).where(catalog.c.group_id.in_(core.group_ids(c,u))).order_by(catalog.c.kind,catalog.c.name)).mappings()]
    @router.post('/resources',status_code=201)
    def add_resource(p:NewResource,u=Depends(core.require('editor'))):
        i=core.uid()
        try:
            with core.engine.begin() as c:
                g=core.choose_group(c,u,p.group_id)
                c.execute(insert(catalog).values(id=i,group_id=g,**values(p)))
                core.event(c,u['id'],'resource_create',i)
        except IntegrityError: raise HTTPException(409,'Dieser Eintrag existiert bereits in der Arbeitsgruppe.')
        return {'id':i}
    @router.patch('/resources/{i}')
    def edit_resource(i:UUID,p:ResourceFields,u=Depends(core.require('editor'))):
        try:
            with core.lifecycle_write() as c:
                old=core.must(core.row(c,catalog,catalog.c.id==str(i)))
                if old['group_id'] not in core.group_ids(c,u): raise HTTPException(404,'Nicht gefunden.')
                c.execute(update(catalog).where(catalog.c.id==str(i)).values(**values(p)))
                core.event(c,u['id'],'resource_update',str(i))
        except IntegrityError: raise HTTPException(409,'Dieser Eintrag existiert bereits in der Arbeitsgruppe.')
        return {'ok':True}
    app.include_router(router)

from app.services import ingest_service, planning_service
from app.services.ontology_v4_release_service import RELATION_DEFINITIONS


def test_capability_keeps_input_primary_key_and_equipment_projection(monkeypatch):
    class Cursor:
        def __init__(self):
            self.calls=[]
            self.results=iter([None,{'equipment_name':'Machine','status':'READY','capability':''}])
        def execute(self,sql,params=()):self.calls.append((sql,params))
        def fetchone(self):return next(self.results)
    cursor=Cursor()
    monkeypatch.setattr(ingest_service,'_insert_source_identity',lambda *args:None)
    record={'record_id':'TEST-CAP','record_type':'resource_capability','business_key':{},
        'source_ref':{'source_system':'test','source_record_id':'cap'},
        'payload':{'capability_id':'CAP-1','equipment_id':'EQ-1','equipment_name':'Machine',
                   'values':{'diameter':10},'capability_type':'DRILLING','version_code':'V1'}}
    kind,identifier,_=ingest_service._write_planning_record(cursor,'TEST',record)
    insert=next(params for sql,params in cursor.calls if 'INSERT INTO resource_capabilities' in sql)
    assert insert[0]=='CAP-1'
    assert (kind,identifier)==('Equipment','EQ-1')


def test_operation_context_expands_all_descendants(monkeypatch):
    captured=[]
    def rows(sql,params=()):
        captured.append(sql)
        if 'SELECT * FROM assembly_objects WHERE object_id=' in sql:return [{'object_id':'ROOT'}]
        return []
    monkeypatch.setattr(planning_service,'mysql_rows',rows)
    planning_service.object_context('ROOT')
    operation_sql=next(sql for sql in captured if 'SELECT DISTINCT op.*' in sql)
    assert 'WITH RECURSIVE object_tree' in operation_sql
    assert 'WHERE ot.object_id IN (SELECT object_id FROM object_tree)' in operation_sql


def test_mapping_includes_nested_assemblies():
    assert any(r[1:4]==('hasPart','AssemblyObject','Assembly') for r in RELATION_DEFINITIONS)

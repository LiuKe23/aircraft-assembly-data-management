from copy import deepcopy
import pytest
from app.services.jsonld_object_ingest_service import parse_jsonld_object_document
from tools.experiment_ch2_validation import dataset


def test_endpoint_type_ablation_keeps_existence_checks():
    doc,_=dataset()
    op=next(n for n in doc['@graph'] if n['@id']=='operation:OP01')
    op['operatesOn'][0]='assembly:SUB2'
    with pytest.raises(ValueError):
        parse_jsonld_object_document(doc)
    model,_=parse_jsonld_object_document(doc,validate_relation_types=False)
    assert any(r.payload.get('object_id')=='SUB2' for r in model.records if r.record_type=='operation_target')
    absent=deepcopy(doc)
    next(n for n in absent['@graph'] if n['@id']=='operation:OP01')['operatesOn'][0]='part:MISSING'
    for check in (True,False):
        with pytest.raises(ValueError,match='Reference must be declared'):
            parse_jsonld_object_document(absent,validate_relation_types=check)

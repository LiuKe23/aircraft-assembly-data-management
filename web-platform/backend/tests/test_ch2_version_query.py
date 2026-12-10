from app.services import planning_service


def test_version_query_uses_parameterized_exact_scope(monkeypatch):
    captured={}
    def rows(sql,params):
        captured.update(sql=sql,params=params)
        return []
    monkeypatch.setattr(planning_service,'mysql_rows',rows)
    assert planning_service.asset_versions('ASSET','V2','P02')['versions']==[]
    assert captured['params']==('ASSET','V2','P02')
    assert 'EXISTS (SELECT 1 FROM asset_version_applicability scope' in captured['sql']
    assert 'av.version_code=%s' in captured['sql']
    planning_service.asset_versions('ASSET')
    assert captured['params']==('ASSET',)

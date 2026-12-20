import json,os
from sqlalchemy import create_engine,text
engine=create_engine(os.environ['DATABASE_URL'])
with engine.connect() as conn:
    conn.exec_driver_sql('SET TRANSACTION READ ONLY')
    row=conn.execute(text('''
        SELECT c.snapshot_revision,c.document_id,c.chunk_id,c.text,c.sources,
               r.original_text,r.original_sha256,d.withdrawn_at,s.published_at
        FROM document_chunks c
        JOIN document_revisions r ON r.snapshot_revision=c.snapshot_revision AND r.document_id=c.document_id
        JOIN documents d ON d.document_id=c.document_id
        JOIN corpus_snapshots s ON s.snapshot_revision=c.snapshot_revision
        ORDER BY c.document_id,c.chunk_index LIMIT 1
    ''')).mappings().one()
    span=row['sources'][0]
    start,end=span['source_start_offset'],span['source_end_offset']
    assert row['original_text'][start:end] == span['original_text']
    assert row['withdrawn_at'] is not None and row['published_at'] is None
    result={"historical_pointer_rows_retained":True,
        "source_slice_matches":True,"document_withdrawn":True,"snapshot_unpublished":True,
        "app_historical_resolver_tested":False,
        "resolver_limit":"Published snapshots only; Phase 9.5 intentionally did not publish the smoke snapshot."}
engine.dispose()
print(json.dumps(result,indent=2))

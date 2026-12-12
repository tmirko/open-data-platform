-- The report data export (Dagster asset report_data); its path comes from EVIDENCE_VAR__report_data.
select * from read_parquet('${report_data}')

# Map sources

## Federal-state boundaries

`federal_states.geojson` is derived from Statistik Austria's municipality boundaries
`STATISTIK_AUSTRIA_GEM_20260101` (dataset `OGDEXT_GEM_1`, vintage 1 January 2026), licensed CC BY 4.0, downloaded from
`https://www.statistik.gv.at/gs-open/GEODATA/ows?service=WFS&version=1.0.0&request=GetFeature&typeName=GEODATA:STATISTIK_AUSTRIA_GEM_20260101&outputFormat=SHAPE-ZIP`.
Municipalities are dissolved into federal states by the first digit of their code (the `state_key`), simplified with a
400 m tolerance, reprojected from EPSG:31287 to WGS84 and rounded to 4 decimals. Each state carries a point for its
logo: its centroid, except Lower Austria's, moved west so its logo stays clear of Vienna's.

Regenerate from the repo root with the shapefile unzipped to `/tmp/geo`:

```sql
-- pixi run duckdb -c ".read derive.sql"
install spatial; load spatial;
copy (
    select
        state_key,
        federal_state,
        if(state_key = 3, 15.4, round(st_x(st_centroid(geom)), 4)) as label_lon,
        if(state_key = 3, 48.45, round(st_y(st_centroid(geom)), 4)) as label_lat,
        geom
    from (
        select
            state_key,
            federal_state,
            st_transform(st_simplifypreservetopology(st_union_agg(geom), 400), 'EPSG:31287', 'EPSG:4326', always_xy := true) as geom
        from (select left(g_id, 1)::int as state_key, geom from st_read('/tmp/geo/STATISTIK_AUSTRIA_GEM_20260101.shp'))
        join read_csv('dbt/seeds/dim_federal_states.csv') using (state_key)
        group by all
    )
    order by state_key
) to 'report/components/federal_states.geojson'
(format gdal, driver 'GeoJSON', layer_creation_options ('COORDINATE_PRECISION=4', 'RFC7946=YES', 'WRITE_NAME=NO'));
```

## Logos and brand colours

Logos are the operators' own files, unmodified. None of the press pages offers an SVG (A1's newsroom and Drei's media
centre offer PNGs only, Magenta's newsroom no logo download), so these are the files the operators serve on their sites:

- `logos/a1.png`: A1's site logo, `https://cdn21.a1.net/image/layout_set_logo?img_id=1106255` (same mark as
  `A1_Logo_Std_Red_Pos_3_L` on `newsroom.a1.com`); brand red `#DA291C` from `a1.net`.
- `logos/magenta.svg`: `https://www.magenta.at/content/dam/magenta_at/images/consumer/images-liquid/logo/t-logo_square_magenta.svg`;
  brand magenta `#E20074` from `magenta.at`.
- `logos/drei.svg`: `https://www.drei.at/media/common/img/logo-drei.svg` (same mark as `drei-logo.png` in Drei's media
  centre); brand colour `#00A0D2`, the CI blue on Drei's media centre pages, which its 2025 brand refresh press
  release keeps as the main colour ("CI-Blau als Hauptfarbe").

Fetched December 2026.

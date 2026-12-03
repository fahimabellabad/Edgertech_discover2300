# Built-in terrains

`terrains.json` lists terrains that load as buttons at start-up and are embedded in the offline build.
It is empty by default, so no survey data is published with the code. Users open their own data with
**📁 Open bathymetry folder…**.

To add a terrain:

```bash
python tools/prepare_bathy.py <grid> data/<site> --name "<Site name>" --register
```

Or copy a prepared folder (`meta.json`, `dem.png`, `map.jpg`) into `data/<site>/` and add an entry:

```json
[
  {"id": "site", "dir": "data/site/", "label": "Site name · 10 m grid"}
]
```

`dem.png` holds the depth as 16 bits in red and green: `(zD - depth) / (zD - zS)`, with `zS` and `zD` taken from `meta.json`.
The blue channel is 255 where there is no data. `meta.json` gives the UTM origin of the top-left corner
(`E0`, `N0`), the cell size `cs`, the grid size `nx` × `ny`, and `zone` / `south`.

Check that you are allowed to publish a dataset before committing it to a public repository.

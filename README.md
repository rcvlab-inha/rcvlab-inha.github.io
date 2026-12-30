# RCV Lab at Inha University

The lab's GitHub Pages website uses the existing Notion Publications catalog and a separate editorial database for News, Album and Join Us. The browser receives a static website. It never needs a Notion token.

## Preview and edit

Run `python3 scripts/publish.py` and `python3 -m http.server 8000 --bind 127.0.0.1 --directory dist`. The public site also works directly from `site/index.html`.

- Edit the navigation, introduction, research areas, contact details and team links in `site/index.html`.
- Colors, typography and responsive layouts are in `site/style.css`. The primary hue is `#DF6725`.
- Routes, search, filters and album controls are in `site/app.js`.
- The approved snapshot in `site/data.js` contains links, image associations and the fallback copy. The live build matches paper titles to retain curated links and images. Update those associations when renaming a paper.
- Test locally with `python3 -m unittest discover -s tests -v`. The Pages workflow also validates the JavaScript before deployment.

## Notion publishing rules

News, Album and Join Us use one database with Title, Section, Date, Summary, Link, Photos and Publish. Only checked rows are exported. Date controls display order, not scheduled release. Upload JPEG, PNG or WebP to Photos for Album. Each image must be under 16 MiB and 40 megapixels. The build removes metadata, resizes the photo if necessary and stores it with the website. External embeds and expiring links are not supported in Photos. Keep private files out of approved records.

Publications reads Name, Publication, Authors and Date from the existing public bibliography. Rows must have all four fields. If a Publish checkbox is later added to that database, only checked rows will appear. Without it the whole bibliography is considered public. Optional HTTPS URL fields Paper, Code, Project and Video override snapshot links. Avoid using a filtered view to protect private records. Bodies, summaries from the bibliography, internal notes and the archive are not exported.

Public snapshots and former commits can remain available in Git history. Unchecking Publish removes an item from the next successful live deployment. It cannot recall files already shared.

## GitHub Pages

Choose **GitHub Actions** as the Pages source. A push to main or a manual run of the RCV Lab website workflow publishes a static artifact. Only `dist/` is deployed.

To enable automatic refresh, give a read-only internal Notion connection access to the two source databases. Configure these repository Actions settings.

| Kind | Name | Value |
| --- | --- | --- |
| Secret | NOTION_TOKEN | Token for the read-only internal connection |
| Variable | NOTION_CONTENT_ID | Editorial data source UUID |
| Variable | NOTION_PUBLICATIONS_ID | Publications data source UUID |
| Variable | NOTION_SYNC | Set to true after configuring the other three values |

The live workflow runs on pushes to main, manual dispatch and hourly at minute 17. Scheduled runs can be delayed by GitHub. A failed live build stops before deployment, preserving the last successful version. When live refresh is off, manual and push deployments use the checked-in public snapshot. To preview live data locally, use Python 3.12, install Pillow, set the three Notion environment variables and run `python3 scripts/publish.py --live`. Keep credentials out of files and logs.

## Credits

The RCV Lab mark, mascot and research illustrations are lab website materials. Montserrat uses the [SIL Open Font License](site/assets/OFL.txt). The GitHub mark is from [Primer Octicons](https://github.com/primer/octicons) under its [MIT license](site/assets/Octicons-MIT.txt).

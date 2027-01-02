# RCV Lab at Inha University

[Visit the website](https://rcvlab-inha.github.io/)

The repository contains the pages, lab directory, publications, images and announcements. GitHub Pages serves the static files directly. Editing and publishing require only access to this repository.

## Update the website

| File | What to edit |
| --- | --- |
| `site/directory.js` | Members, alumni, partner labs and research projects |
| `site/data.js` | Publications, news, albums and recruitment notices |
| `site/index.html` | Navigation, research overview, contact details and section layouts |
| `site/app.js` | Navigation behavior, publication filters and gallery controls |
| `site/mascot.js` | The small walking monkey, its reactions and the motion control |
| `site/style.css` | Colors, fonts and responsive layouts |
| `site/assets/` | Photos, figures, fonts and other approved public media |

To add a record, copy a similar object in the appropriate array and edit its fields. Keep the values in JSON format inside each JavaScript declaration. Use double quotes and separate records with commas. Put approved images under `site/assets/` and reference them from the site root, for example `assets/people/name.jpg`. Use HTTPS for external links.

People need a name, group and photo. Profiles link to the publications list when the name matches an author. For projects, choose `Ongoing` or `Completed` and use `YYYY-MM` for optional dates. Project images open at full size.

Edit [Teams](https://rcvlab-inha.github.io/#teams) and the team links under Join Us in `site/index.html`. [RCV Formula](https://rcvlab-inha.github.io/#formula) has a dedicated page with photos in `site/assets/formula/`. The [@Home](https://inha-united-athome.github.io/Home/) and [Soccer](https://inha-united-soccer.github.io/RoboCup-InhaUnited/) links open the Inha United team sites. Update the LRC status in both sections when the team is ready.

Use `partnerLabs` for [Partner Labs](https://rcvlab-inha.github.io/#partner-labs) in the People menu. Each entry lists the lab name, university (`affiliation`), website (`url`), principal investigator (`pi`), portrait (`photo`) and optional Google Scholar profile (`scholar`). The shared introduction in `site/index.html` describes how the labs collaborate. Keep links to individual papers in Publications.

For every publication, set `image` to the local figure and `alt` to a short description of what it shows. An optional `preview` in `assets/papers/thumbs/` keeps the list fast on mobile. Use the same uncropped figure for both sizes. Selecting a figure opens the full image, and the arrows follow the current search results.

Set `scope` to `Domestic` for [Korean journals and conferences](https://rcvlab-inha.github.io/#publications?scope=Domestic). The default is `International`. Set `type` to `Journal` or `Conference` and keep the list in reverse chronological order. Use `alternateTitle` for a published title in another language and `alternateAuthors` for searchable names in the same order as the byline. Use `keywords` for additional search terms.

Link to the article under `links.Paper` or to the official conference schedule under `links.Program`. When using an original explanatory graphic, label it “Concept illustration” and set `illustration` to `true`. The homepage highlights the latest three papers with research figures.

For press coverage, add one entry per story to `siteContent.news` in `site/data.js`. Give it a short `title`, an original `summary`, the outlet name in `source`, the article `url` and its publication `date` in `YYYY-MM-DD` format. For other coverage of the same event, add outlet names and URLs to that entry’s optional `links` object. The News page shows exact dates for press coverage and month and year for lab announcements. The three newest stories also appear on the homepage.

Every news entry needs a local `image`, descriptive `alt` text and a `credit`. Add a public HTTPS `creditUrl` when a source is available. Use `assets/news/` for new images or reuse the relevant publication figure. An optional `preview` can point to a smaller copy. Set `illustration` to `true` for a concept drawing. To crop a photo in the list, set `imageFocus` to `center` or `bottom`. Both lists open the full image and its credit when a visitor selects a thumbnail.

The homepage keeps the original monkey and rover in `assets/monkey.png`. The SVG in `site/index.html` positions the RB-Y1, Booster K1, ball, stereo camera and LiDAR from `assets/robot-kit.webp`. The three equal squares of `assets/rcv-vehicles.webp` contain the orange mobile robot, RCV-DAMVI with its red rear enclosure and pink bumper, and the RBQ-10 quadruped, in that order. Keep their clipping regions and sensor effects aligned when replacing either sheet.

Click either monkey or a robot to play the scene. The RB-Y1 lifts its cube, the Booster K1 juggles the ball, the mobile robot exchanges radio signals, and RCV-DAMVI spins its wheels in a puff of smoke. The `scanning` class in `site/mascot.js` restarts these animations and the sensors together. Keep each animation and its delay within the 1.65-second reaction. The bottom-right control pauses the scene, which starts paused when reduced motion is enabled. The optional `?view=cover` masthead stays still.

The repository and its history are public. Only commit material cleared for public release. Check photo permissions and strip private metadata before uploading.

## Preview and publish

Open `site/index.html` in a browser for a quick preview. To test and preview the exact publication bundle, run the following commands from the repository root with Python 3.8 or later.

```sh
python3 -m unittest discover -s tests -v
python3 scripts/publish.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [the local preview](http://127.0.0.1:8000/) and check the affected menus on desktop and mobile. The build checks links, image references, section IDs and publication titles. It regenerates `dist/` from `site/` without fetching external data.

A push to `main` runs the [GitHub Pages workflow](https://github.com/rcvlab-inha/rcvlab-inha.github.io/actions/workflows/pages.yml). You can also run it manually on `main`. Only the validated files in `dist/` are deployed. If validation fails, the last successful site stays live.

## Credits

The [RoboCup 2026 photo](https://inha-united-athome.github.io/Home/img/robocup2026_4.jpg) shows Inha United’s @Home team with RB-Y1. The striker image is a video still from [Inha United Soccer](https://inha-united-soccer.github.io/RoboCup-InhaUnited/).

The RCV Lab mark, mascot and research illustrations are lab website materials. The site hosts [Pretendard and Pretendard Std Variable v1.3.9](https://github.com/orioncactus/pretendard/releases/tag/v1.3.9) under the [SIL Open Font License](site/assets/OFL.txt). The browser loads the smaller Std file for Latin text and the full font when Korean characters appear. The GitHub mark is from [Primer Octicons](https://github.com/primer/octicons) under its [MIT license](site/assets/Octicons-MIT.txt).

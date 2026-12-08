# Stations

Everything in this folder shows up as a radio station for everyone who opens the site.

Only upload audio you made or have the rights to share.

## Adding a station

1. Open this `stations` folder on GitHub and click **Add file > Upload files**.
2. Drag in a zip (or audio files) and click **Commit changes**.
3. Wait about 2 minutes. A GitHub Action unzips it, updates `stations.json`, and the site picks it up.

Zip layout works the same as Radio.zip:

- `My Station.zip` with audio files inside = one station called "My Station"
- a zip with folders inside = one station per folder
- a zip with a `Radio` folder inside = one station per folder in `Radio`

Formats: mp3, m4a, ogg, opus, wav, flac, aac. mp3 or m4a is best (small files, plays everywhere).

## Size limits

- GitHub's website upload takes files up to 25 MB each. For bigger zips (up to 100 MB each), use GitHub Desktop.
- Keep the whole repo under about 1 GB. That's GitHub Pages' site limit.

## Removing a station

Delete its folder here (open a file in it, click the ... menu, **Delete file**, for each file), or ask Claude to remove it.

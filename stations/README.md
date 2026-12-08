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

## Where songs are stored

Songs are saved inside the site itself (the `media/` folder), because GitHub release files can't be streamed by a web page. That means the whole site can hold about **1 GB** of audio (GitHub Pages' limit), and each song must be under 95 MB. Uploads that would go over 1 GB are stopped with an error.

You can still hand zips in through a release: attach them to a published release and the job picks them up, then removes the zip.

### From the site (admin panel)

Click the gear button at the top right of the site and log in with your token. On **Add stations**, each row is one upload: pick **Radio station**, **Podcast / talk** or **Music**, paste its imgur.gg link (the normal `imgur.gg/f/...` link works), and optionally type a name. Click **+ Another one** for more rows, then **Add all**. Everything is processed in one job, and the panel tells you when it's done.

Zips attached to a release are radio stations unless the zip name has `(podcast)`, `(talk)` or `(music)` in it, e.g. `My Show (podcast).zip`.

Making the token (one time):

1. Go to github.com/settings/personal-access-tokens/new
2. **Token name**: `Leonida Radio admin`
3. **Expiration**: pick how long it should last (you'll need a new one when it runs out).
4. **Repository access**: choose **Only select repositories**, then pick `fewmet/leonida-radio`.
5. **Permissions**: click **Add permissions** and add **Actions** and **Contents**, both set to **Read and write**. Leave everything else alone.

The admin panel's **Edit stations** tab lets you rename stations, hide whole stations, and hide or rename single songs. Edits are saved in `station-edits.json`; the audio files themselves aren't touched, so anything hidden can be shown again.
6. Click **Generate token**, copy it, and paste it into the site's admin login.

### From a download link

If your zip is already online somewhere with a **direct** download link (the link downloads the zip itself, not a page with a download button):

1. Go to **Actions > Stations from a release or link > Run workflow**.
2. Paste the link into **Direct download link to a station zip**.
3. Leave the release name as `stations` and click **Run workflow**.

## Size limits

- GitHub's website upload (this folder) takes files up to 25 MB each. For bigger zips, use the admin panel with an imgur.gg link.
- Keep all the audio together under about 1 GB. That's GitHub Pages' site limit.

## Removing a station

Delete its folder here (open a file in it, click the ... menu, **Delete file**, for each file), or ask Claude to remove it.

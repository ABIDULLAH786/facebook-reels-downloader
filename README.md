# facebook-reels-downloader
Download all reels on channel with a single command.


Facebook Reels Downloader is simple script written with Python that let you download and save your favorite Facebook reels to your computer in HD(High Defination) quality or in SD(Standard Defination) quality.

Depending upon the available quality of the video, downloader extracts HD quality and SD quality video links. You can choose to download whichever you want. However, in some cases, the only quality available is SD.

All the videos will be in MPEG-4 Part 14 (MP4 😉) format.

![fb_v](demo.gif)

## No command line? Use the app window

Don't want to touch a terminal? There's a point-and-click desktop app that
wraps the same tool in simple buttons - no Python knowledge needed. It works
on **Windows, macOS, and Linux** (it's a standard Tkinter app, included as
`gui.py`, with a launcher for each OS).

1. Download or clone this repo.
2. **Windows:** double-click `run_gui.bat`.
   **macOS:** double-click `run_gui.sh` (or run `./run_gui.sh` in a terminal
   once if your system won't let you double-click a `.sh` file).
   **Linux:** double-clicking a `.sh` file usually doesn't just run it the
   way a `.bat` does on Windows, so run `./create_desktop_shortcut.sh` once
   (double-click it and choose "Run"/"Execute", or run it from a terminal) -
   it adds a real "Facebook Reels Downloader" icon to your Desktop and
   applications menu that you can then just double-click from now on.
3. The first run sets everything up automatically (this can take a minute);
   after that, a window opens right away.
4. Type a name for the channel (just a label for your files), paste the
   Facebook page or reels URL, and click **Download Reels**.
5. A Chrome window will open on the page. Log in to Facebook there, then come
   back to the app window and click **"I've logged in - Continue"**.
6. It starts scrolling the page to load reels. You can scroll the Chrome
   window yourself too - whenever you've seen everything you want, click
   **"Scanning Complete - Download Now"** to stop collecting and start
   downloading right away (or just leave it - it stops on its own once it
   hits the bottom of the page).
7. Watch the log at the bottom until it says **Done**, then click
   **Open Output Folder** to see your videos.

The same window also has a second tab, **"Re-download from a saved list"**,
for re-downloading from a `.csv` file a previous run already saved (skips
re-scanning Facebook). Below the log there's a second row with **Cancel**
(stops everything and closes Chrome cleanly) and **Copy Log** (copies the
full log to your clipboard so you can paste it when asking for help).

## Clone & Configure
```
# clone the repo
$ git clone https://github.com/ABIDULLAH786/facebook-reels-downloader.git

# change the working directory to facebook-reels-downloader
$ cd facebook-reels-downloader

# install the requirements (use the SAME python you will run the script with)
$ python -m pip install -r requirements.txt
```
> Chromedriver is downloaded automatically by Selenium Manager (selenium >= 4.6),
> so you do **not** need to install chromedriver manually.

## Usage (command line)
```
# 1) Collect reels from a channel and download them
#    ALWAYS put the URL in quotes (Facebook URLs contain "&").
python reels.py <channel_name> "<channel_reel_url>"

# 2) Re-download later from the saved list (skips scraping)
python reels.py <channel_name> --from-csv output/<channel_name>.csv

# 3) No arguments: the script asks for the name and the URL.
#    Pasting at the prompt is always safe - the shell never sees it.
python reels.py

# Add --dated-filenames to any of the above to name files
# "DDMMYYYY_<channel_name>_<id>.<ext>" instead of "<id>.<ext>" - handy for
# sorting reels from many channels by upload date and site once collected
# together.
python reels.py jireel "https://www.facebook.com/jireel/reels" --dated-filenames
```

### Quote the URL
A Facebook channel link usually looks like
`https://www.facebook.com/profile.php?id=61554746552594&sk=reels_tab`. The `&` is
a **shell operator**, so an unquoted URL never reaches the script:

| Shell | What happens without quotes |
|---|---|
| PowerShell | refuses to run: *"The ampersand (&) character is not allowed"* |
| cmd.exe | silently cuts the URL at the `&` and tries to run the rest as a command |
| bash / zsh | cuts the URL and puts the command in the background |

Quotes fix all three:
```
python reels.py jireel "https://www.facebook.com/profile.php?id=61554746552594&sk=reels_tab"
python reels.py jireel "https://www.facebook.com/jireel/reels"
```
If a cut-off URL still gets through, the script now detects it, warns you, and
puts the reels tab back before scraping.

### What happens when it runs
A Chrome window opens on the channel page. **Log in to Facebook in that window**
so you can see *all* reels (logged-out users only see the first page), then press
Enter in the terminal to start collecting. The login is remembered for next time.
Reel URLs are saved to `output/<channel_name>.csv` and the videos to
`output/<channel_name>/`.

## Troubleshooting
- **`ModuleNotFoundError: No module named 'selenium'`** — you installed the
  packages into a different Python than the one running the script. Install with
  the same interpreter: `python -m pip install -r requirements.txt` (or
  `python3 -m pip ...`). Check which one you're on with `python -c "import sys; print(sys.executable)"`.
- **`[WinError 2] The system cannot find the file specified`** after
  *"Reached the bottom of the page."* — this was caused by `yt-dlp` not being on
  PATH. Fixed: the script now calls yt-dlp via `python -m yt_dlp`. Pull the latest
  version.
- **Only the first page of reels is downloaded** — you were not logged in.
  Log in when the Chrome window opens, then press Enter to continue.
- **It freezes during download** — fixed. `yt-dlp` output no longer fills a pipe
  that was never read. Pull the latest version. Broken/removed reels are now
  skipped automatically (`-i`).
- **`The ampersand (&) character is not allowed`** (PowerShell), or the URL gets
  cut at the `&` (cmd.exe, bash) — the URL was not quoted. Use
  `python reels.py <channel> "<url>"`, or run `python reels.py` with no arguments
  and paste the URL at the prompt.
- **`... is not recognized as the name of a cmdlet`** — the `python reels.py <channel>`
  part is missing from the command; you ran the bare URL.
- **`Not a Facebook URL`** — the argument order is `<channel_name>` first, then the URL.
- **`ModuleNotFoundError: No module named 'tkinter'`** (GUI only, Linux) — your
  Python wasn't installed with Tk support. Install it with your package
  manager, e.g. `sudo apt install python3-tk` on Debian/Ubuntu, then run
  `run_gui.sh` again.
- **"Couldn't start Chrome" / `session not created: Chrome instance exited`**
  — an earlier Chrome window for this tool is still open (or didn't close
  properly after a crash or force-quit) and is holding the profile locked.
  Close any Chrome window whose toolbar says *"Chrome is being controlled by
  automated test software"*, wait a few seconds, then try again. In the GUI,
  use **Copy Log** to grab the full error if you need to share it.

## For your Attention
If you are downloading copyrighted content you should respect author's rights and use the content either for personal purposes or for non-commercial needs with proper mention and authorisation from the author.

## Tests
```
python -m unittest discover -s tests -v
```
No extra dependencies; the URL handling is covered by plain `unittest`.

## Support & Contributions
- Please ⭐️ this repository if this project helped you!
- Contributions of any kind welcome!

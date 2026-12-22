<h1><img src="docs/images/FL_Dropper.png" alt="FL Dropper icon" width="40" align="top">FL Dropper</h1>

Producer: **Nelson Fernandez Jr. (NFX @ Warbeats)**

**[Download FL Dropper for Windows or macOS](https://github.com/nfxbeats/fldropper/releases)**

Open a release and choose your platform's **FLDropper ZIP** under **Assets**. Extract it and launch the app; Python and setup scripts are not required. GitHub's **Code → Download ZIP** and **Source code** links contain development files. The source installation instructions below are for running or developing the Python project.

Drop FL Studio presets, samples, scripts, projects, folders, or ZIP files into one small window and copy them to the right place. FL Dropper keeps your original files and archives unchanged.

## Run from source on Windows

1. Download this repository and extract the ZIP, or clone it. Keep the entire folder together in a writable location, such as your Documents folder.
2. Double-click **setup.bat**. Internet access is needed to install dependencies.
3. If Python 3.12 or newer is missing, setup calls **get-python.bat** and asks before attempting a per-user Python 3.12 installation through WinGet. If WinGet is unavailable or installation fails, install Python from [python.org](https://www.python.org/downloads/), enable **Add Python to PATH** if offered, and rerun **setup.bat**.
4. Wait for **Setup complete**, then double-click the **FL Dropper** desktop shortcut or **run.bat**.

You can run **get-python.bat** separately to check Python first. It prompts before installing anything; WinGet may also display license prompts. Existing compatible Python installations are kept.

Setup installs everything the app needs. If setup needs repair, close FL Dropper and run **setup.bat** again. Settings and other app files are preserved.

Setup also creates or refreshes the desktop shortcut. If you move the app folder, rerun **setup.bat** to update it. Keep the icon and other app files together in that folder. If shortcut creation fails, **run.bat** remains available.

## Run from source on macOS (experimental)

1. Download and extract the repository into a writable folder. Keep the entire folder together, including **FL Dropper.app** and the `scripts` folder.
2. Open Terminal, type `cd `, drag the extracted app folder into Terminal, and press Return.
3. Run:

   ```bash
   bash setup.command
   ```

4. If Python 3.12 or newer is missing, setup calls **get-python.command**. With Homebrew already installed, it asks before installing Python 3.12. Without Homebrew, it offers to open the [official Python download page](https://www.python.org/downloads/macos/). Complete that installer, then rerun `bash setup.command`. The official installer may require an administrator password. Homebrew itself is not installed automatically.
5. Wait for **Setup complete**, then double-click **FL Dropper.app** to launch without Terminal.

Internet access is needed to install dependencies. You can run `bash get-python.command` separately to check Python first. Setup installs the app’s dependencies for you.

Close FL Dropper before rerunning setup to repair or update it. Settings and other app files are preserved.

Keep **FL Dropper.app** in the downloaded app folder. To put a shortcut elsewhere, create a Finder alias rather than moving the app launcher. For troubleshooting, run `bash run.command` in Terminal to see errors, or check `~/Library/Logs/FLDropper.log`.

macOS support is experimental and has not been verified on a Mac. When folder settings are empty, FL Dropper first checks `~/Documents/Image-Line/FL Studio/` for an existing, readable User Data folder and uses it automatically, with `~/Documents/Image-Line/` as Shared User Data. Saved folder choices are preserved.

For the installation, it checks `/Applications` and `~/Applications` for `FL Studio*.app` bundles. It reads `Contents/Info.plist` without launching FL Studio and verifies the declared executable and internal FL resource tree. The installation root is `Contents/Resources/FL` inside the bundle, as described in [Image-Line's installation manual](https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/app_flstudioinstallationfiles.htm). The newest identifiable version is used automatically; equal-version installations require a choice in Settings. Versions come from `CFBundleShortVersionString`, falling back to a numeric app name when needed. Short majors such as `26` and year majors such as `2026` compare equally; no current release year is hardcoded. Unversioned bundles are offered only if no versioned installation is found.

Discovery is optional: browse manually in Settings for moved apps or custom User Data locations. Manual installation-folder validation checks existence and access without requiring a particular layout. Choose a root that matches your destinations' relative paths. Copy errors, including insufficient write permissions, report the failing path. macOS folder discovery is tested with synthetic bundles and platform mocks on Windows; live Mac discovery and in-FL-Studio imports remain unverified.

## First-time setup

1. Open **Settings** and check the detected FL Studio folders.
2. Use **Auto detect folders** or browse if a folder is missing or incorrect.
3. Choose destinations for content you organize yourself, such as samples and projects.
4. Click **Save**.

The folder settings mean:

| Setting | What to select |
| --- | --- |
| **FL Studio Install Folder** | Your FL Studio program folder. |
| **Shared User Data Folder** | The Image-Line parent folder shown in FL Studio's File settings. |
| **User Data Folder** | Read-only: the `FL Studio` subfolder inside Shared User Data. Updates automatically when you change the shared folder. |

Prefer user-data destinations for your own presets so they carry over when you upgrade FL Studio. You only need to configure the folders used by your destinations.

## Usage of FL Dropper

1. Leave the destination dropdown on **Auto Detect**, or select a destination yourself.
2. Drop files, folders, or ZIP archives onto **Drop files or folders here**. You can also click the panel to select files.
3. Review any destination choices or folder/ZIP import summary, then confirm.

<img src="docs/images/FL_Dropper_Main_Window.png" alt="FL Dropper Window" width="480">

**Auto Detect** chooses destinations for recognized content. Follow any prompts or error messages if an import cannot be identified.

Folders and ZIPs containing `.zgeproj` objects suggest **ZGameEditor objects (.zgeproj)** in the import summary. Their internal folders, images, and other companion assets stay together. Packages with incompatible primary content require a compatible destination instead.

Drop a complete folder or ZIP when presets or scripts need companion files such as samples, helpers, or images. To keep a package together in one place, select a destination before dropping it. Project ZIPs can be kept as ZIP files when offered.

For scores and MIDI files, choose an existing Scores subfolder or create one when prompted.

The highlighted text appears after a drop and shows the filename and plugin. Progress and **Cancel** appear while work is running. The status line reports the results; **Details…** opens individual file details in a separate dialog. After files are copied, **Open folder** opens the import destination. The main window stays the same size.

### Duplicate filenames

If a destination already contains a file with the same name, choose **Replace**, **Skip**, **Keep both**, or **Cancel remaining**. **Keep both** adds a number to the new filename. You can apply your choice to the remaining conflicts in that import.

In **Settings → Advanced**, **Always replace duplicate files (without prompting)** enables automatic replacement for future imports. It is **off by default**.

## Add or change destinations

Open **Settings → Destinations → Add plugin folder…**, choose a folder, and enter the plugin name. Click **Save** to keep the location in the destination dropdown for future use. Cancelling Settings discards the change.

Use **Settings → Destinations** to search, rename, edit, disable, or delete destinations and change their accepted file extensions. **Manage destinations…** at the bottom of the main destination dropdown opens this tab directly. FL Studio root folders and detection are under **Folders**; configuration-file tools are under **Advanced**. A destination with no extensions accepts any file when selected manually. Samples and projects can go into folders of your choice. The Scores destination is also editable.

### VST3 plugins and destination updates

On every launch, FL Dropper checks for these documented VST3 folders and adds missing destinations to that copy's configuration:

| Platform | Location |
| --- | --- |
| Windows, current user | `%LOCALAPPDATA%\Programs\Common\VST3` |
| Windows, all users, 64-bit | `C:\Program Files\Common Files\VST3` |
| Windows, all users, 32-bit | `C:\Program Files (x86)\Common Files\VST3` |
| macOS, current user | `~/Library/Audio/Plug-ins/VST3` |
| macOS, all users | `/Library/Audio/Plug-ins/VST3` |

Windows paths above are examples: the app resolves Windows Known Folders rather than hardcoding the drive or querying plugin registry keys. Only existing, readable directories without symlink/reparse-point ancestors are added. The check does not create system folders. If a folder is absent, later launches check again; you can also configure a destination manually in Settings. This is a local configuration update check, with no downloads or network requests.

Existing destinations, custom paths, disabled entries, and the last selection are preserved. A manually configured destination at the same path is retained instead of adding a duplicate. Successfully handled destinations are recorded in `discovered_vst3_destinations`; deleting one later keeps it deleted. Updates save atomically, and malformed configuration is preserved for repair.

Auto Detect remembers your VST3 destination in `preferred_vst3_destination`, including after restarting. For newly discovered standard locations, it prefers the current-user folder, then the native system folder; it never chooses a 32-bit folder over an available native folder. If several custom VST3 locations need a choice, the location you confirm becomes the default for later imports. Choosing another VST3 destination for an import updates that preference. Disabled or unavailable locations are not used as the preferred route. Settings labels the selected location **VST3 default**. **Settings → Auto detect folders** also adds verified VST3 locations; click **Save** to keep them and the default.

Drop a `.vst3` file to copy it to the preferred location automatically. Bundle folders and ZIP packages still show the import summary with the preferred destination preselected. Bundles retain their names, internal directories, and resources; internal presets/scripts are treated as plugin assets. ZIP packages containing bundles retain the normal package layout. Multiple custom destinations without a preference require a choice once. Links inside packages are skipped and reported. The app copies plugins without loading them or running an installer; vendor installers may be needed for plugins with additional dependencies. Protected folders report permission failures; the app does not elevate. Host support for user-local folders should be checked in your FL Studio version.

Paths verified against [Steinberg's VST3 plug-in locations](https://steinbergmedia.github.io/vst3_dev_portal/pages/Technical%2BDocumentation/Locations%2BFormat/Plugin%2BLocations.html) and [Microsoft's Known Folder identifiers](https://learn.microsoft.com/en-us/windows/win32/shell/knownfolderid). The optional network and application-private locations are not automatically added. Windows Known Folder resolution and temporary-file copy workflows are tested on Windows; macOS discovery is covered by mocked platform tests, without live macOS or in-FL-Studio validation.

## Update

Close FL Dropper and update or replace the downloaded app files, keeping your `config.json` to preserve settings. On Windows, rerun **setup.bat**, then launch with the desktop shortcut or **run.bat**. On macOS, rerun `bash setup.command`, then open **FL Dropper.app**.

Updates add **ZGameEditor HUD fonts** as a default destination for `.ttf` and `.zfo`. Auto Detect routes these files to `Plugins/Fruity/Effects/ZGameEditor Visualizer/Effects/HUD/fonts` inside your selected **FL Studio Install Folder**. Existing install-folder detection supplies the base; if several installations are found, choose one in Settings. The destination follows changes to that base folder and remains editable. Existing settings are preserved, and a font destination you later delete stays deleted. These are HUD fonts; `.otf` is not included and fonts are not registered with Windows.

## Your settings

Folders, destinations, and preferences are saved in **config.json in the app folder**. Each copy of FL Dropper has its own settings.

Built-in destinations come directly from FL Tools; no `defaults.json` file is needed. Updates add newly introduced destinations to your saved configuration while preserving custom folders, edited paths, disabled entries, and preferences. Once a built-in destination has been offered, deleting it keeps it deleted.

To reset a copy, close the app and rename its `config.json` as a backup. To move your settings to another copy, copy that file. **Settings → Advanced → Open configuration** opens the configuration file after it has been saved. Keep the app in a writable folder.

Settings from older versions stored under your user profile are not imported automatically. To keep them, copy the old `config.json` into the app folder before launching.

## Troubleshooting

- **Python is missing or too old:** install Python 3.12 or newer, then rerun setup.
- **The app will not start:** run setup again. On Windows, check any messages in the launcher window. On macOS, use `bash run.command` in Terminal to see errors, or check `~/Library/Logs/FLDropper.log`.
- **Auto Detect finds nothing:** browse to your folders in Settings. Automatic discovery is optional.
- **A preset is not recognized:** choose its destination manually. Not every preset format can be identified automatically.
- **Access denied:** check the destination shown in the error. Choose a writable user-data location where appropriate; FL Studio's program folder may be protected.
- **A ZIP cannot be imported:** check that it opens normally and is not encrypted. Unsafe or oversized archives may be rejected.

Implementation details and development checks are in [devnotes.md](devnotes.md).

## Standalone builds with GitHub Actions

To start the GitHub Actions build from Windows, install [GitHub CLI](https://cli.github.com),
run `gh auth login`, then double-click **build.bat** or run
`.\build.bat --no-pause` in PowerShell. Commit and push your changes first.
The BAT file verifies a clean checkout and matching local/remote commits, reads
`__version__`, then creates and pushes its version tag (such as `v0.9.0b4`) to
trigger **Build desktop apps**. Runs appear under that version tag, not `main`.
If the tag already points to the same commit on GitHub, it dispatches a build
on that tag. A tag used for different code requires a version increment.
After all three platform builds succeed, tag builds publish the Windows and macOS ZIPs
on the [Releases page](https://github.com/nfxbeats/fldropper/releases), with download links
and generated release notes. Beta, alpha, release-candidate, and development versions
are marked as prereleases. Manual branch builds produce Actions artifacts only.
Use `.\build.bat --check` to verify prerequisites without creating/pushing tags
or starting a build. Existing release tags are never moved.

The current version is defined by `__version__` in `fldropper/__init__.py`.
It also supplies the Python package version, window title, and build filenames.
The source macOS launcher's `FL Dropper.app/Contents/Info.plist` records the
numeric release `0.9.0` and build `4`; keep its metadata in sync for releases.
For example, Windows beta builds use `FLDropper-0.9.0b4-Windows-AMD64.zip`;
the GitHub Actions download is that ZIP directly, without an outer archive.

To release an update, change that one version value and commit it. Use
`0.9.0b5` for the next beta, `0.9.0` for the stable release, and versions such
as `0.9.1` for subsequent fixes. Push a matching tag (for example,
`git tag v0.9.0b4` followed by `git push origin v0.9.0b4`) to trigger builds,
or run the workflow manually. Filenames always use the committed version.
The older `v0.9.0.beta` tag is left unchanged; `0.9.0b1` uses Python's standard
beta version spelling. Configuration schema versions are independent.

After pushing the repository, open **Actions → Build desktop apps → Run workflow**.
The workflow builds Windows x64, macOS Apple Silicon, and macOS Intel apps with
PyInstaller. For a matching version tag, download your platform's ZIP from Releases and extract
it once. Keep the entire Windows app folder (including
`_internal`) or the complete Mac `.app` bundle together. Python is not required
to run these builds. Builds are unsigned and Mac interactive behavior still
needs verification. See [build details](.github/packaging/README.md).

Release publication waits for every platform build, stages assets in a draft, and publishes
only after the uploads succeed. Retrying a published version leaves its release and assets
unchanged; increment the version for a new release. The workflow uses GitHub's built-in
token with release-write permission only in its publishing job; no extra secret is required.

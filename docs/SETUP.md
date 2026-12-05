# One-time setup

No token or secret is needed: the component forks are public, and the
workflow publishes releases with the `GITHUB_TOKEN` that GitHub provides
automatically.

0. **Fork BackPork** to your account as `SHARKSIT/BackPork`
   (from <https://github.com/EchoStretch/BackPork>). The workflow builds the
   default branch of that fork. If you name the fork differently, change
   `BACKPORK_REPO` in `.github/workflows/build.yml`. `SHARKSIT/kstuff-ng`
   is the same fork used by RunGames-NG.
1. **Add the files** of this repository to
   <https://github.com/SHARKSIT/RunPKG-NG> (branch `main`) and commit.
2. **Enable Actions** (Settings -> Actions -> General -> *Allow all actions*)
   if they are disabled.
3. **Check the workflow permissions** (Settings -> Actions -> General ->
   *Workflow permissions*). The workflow asks for `contents: write` only in
   the job that publishes the release. If that job fails with HTTP 403,
   select *Read and write permissions* here and run it again.
4. **Run it once by hand**: Actions -> *Build RunPKG-NG* -> *Run workflow*
   -> tick *force*. This is the first real build; it takes a while because
   Kstuff-NG builds SQLite and the crypto libraries first.
5. From then on the workflow runs by itself every 30 minutes and only builds
   when one of the two forks has a new commit.

## What to check after the first run

* The `kstuff` and `backpork` jobs are green. The `backpork` log shows
  `ALL TESTS PASSED` twice (patch syntax check and backport behaviour test)
  and the `[ok] ... NoNotify` / backports lines.
* If the `backpork` build fails at the link step, the SDK release may not
  ship one of the libraries listed in BackPork's `Makefile`
  (`-lkernel_sys -lSceSystemService -lSceSysCore`): paste the log.
* The `bundle` job shows `ALL TESTS PASSED` (launcher test) and the
  `ok: ... embedded at offset` lines (bundle verification).
* A new release appears with `RunPKG-NG.elf`, its `.sha256`,
  `BUILD-INFO.json` and `RunPKG-NG-licenses.zip`.

## Notes

* **Scheduled workflows** can be delayed by GitHub, and GitHub disables
  scheduled workflows of public repositories after 60 days without
  repository activity. If builds stop appearing, open the Actions tab and
  re-enable the workflow.
* **Fork synchronisation** is outside this repository: the workflow builds
  whatever is on the default branch of each fork at that moment.
* **Many releases**: a release is created for every new combination of
  component commits. Old releases can be deleted from the Releases page at any
  time; they are not needed by the workflow.

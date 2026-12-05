# Credits

RunPKG-NG does not contain any original payload code from this repository:
it builds, patches and bundles the work of the developers below. The
authoritative credit lists are the ones in the component projects; this file
only summarises them. If you are a contributor and your name is missing or
wrong, please open an issue.

## Kstuff-NG

Project: <https://github.com/EchoStretch/kstuff-ng>
(built here from the fork <https://github.com/SHARKSIT/kstuff-ng>)

* **EchoStretch**, **Drakmor**, **ArkSama** and **Fuuko**: the authors named
  in the payload's own startup message ("By EchoStretch, Drakmor, ArkSama and
  Fuuko").
* **sleirsgoevy**: author of the original kstuff code the project derives
  from (`ps4jb-payloads`), as stated in the upstream release notes.
* License: GNU GPL v3. The third-party libraries it uses (BearSSL,
  isa-l_crypto, SQLite) keep their own licenses, which are collected in
  `RunPKG-NG-licenses.zip` with every release.

## BackPork

Project: <https://github.com/EchoStretch/BackPork>
(built here from the fork <https://github.com/SHARKSIT/BackPork>)

As listed in the project's README:

* **idlesauce**: the idea, code and support (original concept and some code).
* **BestPig**: named as author in the payload's startup message.
* **john-tornblom**: the SDK.
* **EchoStretch**: testing of the patches.
* **kira**, **SlimGary** and **Hakim**: help, support and encouragement, as
  thanked by the author.
* License: the repository contains the GNU GPL v3 text; its README also
  states that the project is provided for educational and research purposes.

## Tooling

* **PS5 Payload SDK** (<https://github.com/ps5-payload-dev/sdk>), by John
  Törnblom and contributors: used to build every component and the launcher.
* The ELF loader that receives the payload on port 9021 (for example
  `ps5-payload-elfldr` from the same organisation).

## RunPKG-NG

The launcher, the NoNotify and backports patches and the build automation in
this repository are by **SHARKSIT**, released under the GNU GPL v3 (see
`LICENSE`).

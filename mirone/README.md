# MIRONE Remote — Windows x64 experimental build

Based on RustDesk 1.5.5 (c8fcee54fa301850cbe22190e0c2dc38ba4f67bf) and the pinned upstream hbb_common submodule. AGPL-3.0: see LICENCE. Corresponding source and the deterministic patch script are in this public fork.

This is an unsigned experimental portable **folder** build, not a production installer. Extract the complete ZIP; run MironeRemote.exe as a standard user. Do not copy over an installed RustDesk, run elevated, or enable unattended access in this pilot. Do not publish a release or install it fleet-wide until coexistence is tested.

The application name and named-pipe/config identity are distinct; installation UI and the upstream installer service-control hook are disabled for the pilot. Some upstream internal names remain. No guarantee of fully isolated behavior, including incoming hosting or updater behavior, has been established. Test on a noncritical machine. Do not use any offered updater for this experimental build.

Private server settings are not in the repository. Import the configuration from your authorized RD Panel Install client page once, then sign in separately. Keep passwords, tokens and configuration exports out of GitHub. Stock RustDesk configuration and service must remain unchanged.

Build uses a reduced copy of the upstream pinned bridge and Windows x64 Flutter CI steps, without signing, release publication, MSI, optional device/printer driver payloads, or other platform builds.

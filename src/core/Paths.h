#pragma once
// Where the app keeps its files. SHADETUBE_DATA_DIR (dev / tests) puts everything (settings, logs, caches) in that one
// folder instead, so a test run never touches the user's profile.
//
// Windows: everything under %LOCALAPPDATA%\AaryanTube (created on first use).
// Linux (XDG base directories; Flatpak points them into ~/.var/app/<id>/):
//   appData()       $XDG_DATA_HOME/AaryanTube    (~/.local/share/AaryanTube: library, session, accounts, lists...)
//   settingsFile()  $XDG_CONFIG_HOME/AaryanTube/settings.json   (~/.config/AaryanTube)
//   cacheDir()      $XDG_CACHE_HOME/AaryanTube   (~/.cache/AaryanTube: disposable)
//   logDir()        $XDG_STATE_HOME/AaryanTube/logs   (~/.local/state/AaryanTube/logs)
//   runtimeDir()    $XDG_RUNTIME_DIR/AaryanTube  (sockets, locks; 0700, gone at logout)
#include <filesystem>

namespace st::paths {

const std::filesystem::path& appData();
std::filesystem::path logDir();
std::filesystem::path cacheDir();      // disposable: images, stream metadata
std::filesystem::path imageCacheDir();
std::filesystem::path downloadsDir();  // offline downloads, kept for the app's own use (<appData>\downloads)
std::filesystem::path settingsFile();
std::filesystem::path runtimeDir();    // per-session, private (Windows: appData())
#ifndef _WIN32
std::filesystem::path executable();    // the running binary, resolved (Linux: /proc/self/exe; macOS: _NSGetExecutablePath)
#endif

} // namespace st::paths

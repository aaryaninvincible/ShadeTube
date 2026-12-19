// Android's halves of the clipboard, the native menu and the file dialogs (ui/Clipboard.h, ui/NativeMenu.h,
// ui/FileDialog.h). The desktop settings the widgets follow (ui::sys) are in Window_android.cpp.
#include "core/Android.h"
#include "core/Log.h"
#include "core/Utf.h"
#include "ui/Clipboard.h"
#include "ui/FileDialog.h"
#include "ui/NativeMenu.h"
#include "ui/Popups.h"

#include <chrono>
#include <condition_variable>
#include <mutex>

namespace st::ui {

namespace clipboard {

void setText(Window*, const std::wstring& text) {
    JNIEnv* e = android::env();
    if (!e) return;
    jstring s = android::newString(e, toUtf8(text));
    android::callVoid("setClipboard", "(Ljava/lang/String;)V", s);
    e->DeleteLocalRef(s);
}

void readText(Window*, std::function<void(std::wstring text)> done) {
    if (done) done(toWide(android::callString("getClipboard", "()Ljava/lang/String;")));
}

bool setImage(const uint8_t*, int, int, int) { return false; }

} // namespace clipboard

// The app's own menu (ui/Popups) at the anchor: Android has no native popup menu for a drawn surface.
namespace nativemenu {

void popup(Window* window, gfx::Point anchor, const std::vector<Item>& items, std::function<void(int id)> chosen) {
    std::vector<MenuItem> menu;
    for (const Item& it : items) {
        if (it.id == 0) {
            menu.push_back(MenuItem::sep());
            continue;
        }
        MenuItem m;
        m.label = it.label;
        m.checked = it.checked;
        m.action = [chosen, id = it.id] {
            if (chosen) chosen(id);
        };
        menu.push_back(std::move(m));
    }
    Menu::open(window, anchor, std::move(menu));
}

} // namespace nativemenu

// The system document picker (Storage Access Framework): MainActivity.pickFiles opens ACTION_OPEN_DOCUMENT and copies
// the chosen files into the app's cache (content:// URIs stay in Java), then calls nativeFilesPicked with their paths.
namespace filedialog {

namespace {
std::mutex g_pickMutex;
std::condition_variable g_pickCv;
long long g_pickId = 0;        // the latest request
bool g_pickDone = false;       // its answer arrived
std::vector<std::filesystem::path> g_pickResults;
} // namespace

std::filesystem::path save(Window*, const Options& o) {
    ST_LOG_INFO("ui", "file dialog \"{}\": not available on Android yet", toUtf8(o.title));
    return {};
}

std::vector<std::filesystem::path> open(Window*, const Options& o, bool multiple) {
    std::unique_lock lock(g_pickMutex);
    const long long id = ++g_pickId;
    g_pickDone = false;
    g_pickResults.clear();
    lock.unlock();
    // The picker runs in another activity: this (the native UI) thread waits for nativeFilesPicked below.
    st::android::callVoid("pickFiles", "(JZ)V", static_cast<jlong>(id), static_cast<jboolean>(multiple ? JNI_TRUE : JNI_FALSE));
    lock.lock();
    // Give up waiting if the activity never answers (e.g. the process was sent to the background and killed): 10 min.
    g_pickCv.wait_for(lock, std::chrono::minutes(10), [id] { return g_pickDone && g_pickId == id; });
    if (!g_pickDone || g_pickId != id) {
        ST_LOG_INFO("ui", "file dialog \"{}\": no answer from the system picker", toUtf8(o.title));
        return {};
    }
    return std::move(g_pickResults);
}

std::filesystem::path folder(Window*, const Options& o) {
    ST_LOG_INFO("ui", "folder dialog \"{}\": not available on Android yet", toUtf8(o.title));
    return {};
}

} // namespace filedialog

} // namespace st::ui

// MainActivity.onActivityResult -> the picked files (cache paths) for the request `id` (empty when cancelled).
extern "C" JNIEXPORT void JNICALL Java_com_aaryaninvincible_aaryantube_MainActivity_nativeFilesPicked(JNIEnv* env, jclass,
                                                                                                    jlong id,
                                                                                                    jobjectArray paths) {
    std::vector<std::filesystem::path> picked;
    if (paths && env) {
        const jsize n = env->GetArrayLength(paths);
        for (jsize i = 0; i < n; ++i) {
            auto s = static_cast<jstring>(env->GetObjectArrayElement(paths, i));
            std::string utf8 = st::android::toUtf8(env, s);
            if (s) env->DeleteLocalRef(s);
            if (!utf8.empty()) picked.emplace_back(st::toWide(utf8));
        }
    }
    {
        std::lock_guard lock(st::ui::filedialog::g_pickMutex);
        if (static_cast<long long>(id) == st::ui::filedialog::g_pickId) {
            st::ui::filedialog::g_pickResults = std::move(picked);
            st::ui::filedialog::g_pickDone = true;
        }
    }
    st::ui::filedialog::g_pickCv.notify_all();
}

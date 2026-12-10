// New-game CSV selection, validation and per-collection history routing.
#pragma once
static WCHAR selectedCsvPath[MAX_PATH], argumentCsvPath[MAX_PATH];
static char baseHistoryPath[MAX_PATH], historyDirectoryArgument[MAX_PATH];
static bool explicitHistoryPath, collectionProbeMode, collectionClaimProbe, forceCollectionMenu,
    collectionRememberProbe;
static bool collectionMenuActive, collectionMenuValid, collectionMenuProbe;
static WCHAR collectionMenuPath[MAX_PATH];
static U16 collectionMenuProbeKey;
static U16 nextKey(bool consume);
static bool beginPrizeGame();
static void convertPixels();
static void artifact(const char *name, const void *data, U32 size);
static void pixelRect(int x, int y, int width, int height, U32 color);
static void pixelText(const char *text, int x, int y, int scale, U32 color);
static U32 collectionTotal, collectionRegular;
static const WCHAR *collectionError = L"";
static unsigned wideLength(const WCHAR *text) {
    unsigned n = 0;
    while (text[n])
        n++;
    return n;
}
static void wideCopy(WCHAR *out, const WCHAR *text) {
    while ((*out++ = *text++)) {
    }
}
static bool wideEqual(const WCHAR *left, const WCHAR *right) {
    while (*left && *left == *right) {
        left++;
        right++;
    }
    return *left == *right;
}
static void defaultCsvPath(WCHAR path[MAX_PATH]) {
    WCHAR folder[MAX_PATH];
    folder[0] = path[0] = 0;
    if (!MultiByteToWideChar(CP_ACP, 0, gameRoot, -1, folder, MAX_PATH) ||
        wideLength(folder) + 13 >= MAX_PATH)
        return;
    wsprintfW(path, L"%s\\PUZZLES.CSV", folder);
}
static bool canonicalCsvPath(const WCHAR *input, WCHAR path[MAX_PATH], WCHAR key[MAX_PATH]) {
    WCHAR joined[MAX_PATH], full[MAX_PATH];
    if (!input[0] || wideLength(input) >= MAX_PATH - 1)
        return false;
    if (input[0] != '\\' && input[1] != ':') {
        WCHAR folder[MAX_PATH];
        MultiByteToWideChar(CP_ACP, 0, gameRoot, -1, folder, MAX_PATH);
        if (wideLength(folder) + wideLength(input) + 2 >= MAX_PATH)
            return false;
        wsprintfW(joined, L"%s\\%s", folder, input);
        input = joined;
    }
    DWORD n = GetFullPathNameW(input, MAX_PATH, full, 0);
    if (!n || n >= MAX_PATH)
        return false;
    n = GetLongPathNameW(full, path, MAX_PATH);
    if (n >= MAX_PATH)
        return false;
    if (!n)
        wideCopy(path, full); // Missing defaults can still be identified.
    return LCMapStringW(LOCALE_INVARIANT, LCMAP_UPPERCASE, path, -1, key, MAX_PATH) != 0;
}
static bool collectionHistoryPath(const WCHAR *path, char result[MAX_PATH]) {
    result[0] = 0;
    if (noHistory)
        return true;
    if (explicitHistoryPath) {
        lstrcpyA(result, baseHistoryPath);
        return true;
    }
    WCHAR current[MAX_PATH], key[MAX_PATH], defaultPath[MAX_PATH], defaultKey[MAX_PATH];
    defaultCsvPath(defaultPath);
    if (!canonicalCsvPath(path, current, key) ||
        !canonicalCsvPath(defaultPath, current, defaultKey))
        return false;
    if (wideEqual(key, defaultKey)) {
        lstrcpyA(result, baseHistoryPath);
        return true;
    }
    // SHA-1 is a stable filename identifier, not an authentication mechanism.
    // PROV_RSA_FULL / CALG_SHA1 also work on the XP compatibility target.
    HCRYPTPROV provider = 0;
    HCRYPTHASH hash = 0;
    BYTE digest[20];
    DWORD size = sizeof(digest);
    bool ok = CryptAcquireContextW(&provider, 0, 0, PROV_RSA_FULL, CRYPT_VERIFYCONTEXT) != 0;
    if (ok)
        ok = CryptCreateHash(provider, CALG_SHA1, 0, 0, &hash) != 0;
    if (ok)
        ok = CryptHashData(hash, (const BYTE *)key, wideLength(key) * sizeof(WCHAR), 0) != 0;
    if (ok)
        ok = CryptGetHashParam(hash, HP_HASHVAL, digest, &size, 0) != 0 && size == 20;
    if (hash)
        CryptDestroyHash(hash);
    if (provider)
        CryptReleaseContext(provider, 0);
    if (!ok)
        return false;
    char folder[MAX_PATH], hex[41];
    lstrcpyA(folder, baseHistoryPath);
    int slash = length(folder) - 1;
    while (slash >= 0 && folder[slash] != '\\')
        slash--;
    if (slash < 0 || slash + 55 >= MAX_PATH)
        return false;
    folder[slash] = 0;
    const char *digits = "0123456789abcdef";
    for (int i = 0; i < 20; i++) {
        hex[i * 2] = digits[digest[i] >> 4];
        hex[i * 2 + 1] = digits[digest[i] & 15];
    }
    hex[40] = 0;
    wsprintfA(result, "%s\\PUZZLES-%s.HST", folder, hex);
    return true;
}
static bool validateCollection(const WCHAR *input, WCHAR canonical[MAX_PATH], U32 *total,
                               U32 *regular) {
    WCHAR key[MAX_PATH];
    U8 records[336];
    *total = *regular = 0;
    if (!canonicalCsvPath(input, canonical, key)) {
        collectionError = L"Choose a CSV file with a shorter, valid path.";
        return false;
    }
    unsigned n = wideLength(key);
    if (n < 4 || !wideEqual(key + n - 4, L".CSV")) {
        collectionError = L"Choose a file ending in .csv.";
        return false;
    }
    HANDLE file = CreateFileW(canonical, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING,
                              FILE_ATTRIBUTE_NORMAL, 0);
    if (file == INVALID_HANDLE_VALUE) {
        collectionError =
            L"Cannot read this file. Check its location and permissions, or browse to another CSV.";
        return false;
    }
    CloseHandle(file);
    if (!loadCsvNative(0, 1987, total, records, 0, 0, 0, CSV_ANY, 0, regular, canonical)) {
        collectionError = L"CSV must have PUZZLE and CATEGORY columns and 1 to 100,000 playable "
                          L"puzzles. Check its formatting and board fit.";
        return false;
    }
    if (!*regular) {
        collectionError = L"This file only has bonus puzzles. Include at least one regular puzzle; "
                          L"bonus labels are optional.";
        return false;
    }
    collectionError = L"";
    return true;
}
// Per-installation preference, kept separate from CSVs and machine-wide history.
// UTF-16 INI text preserves Unicode paths. Replace the complete file atomically.
static const WCHAR settingsPrefix[] = L"\xfeff[Puzzles]\r\nFile=";
static bool collectionSettingsPath(WCHAR path[MAX_PATH]) {
    WCHAR root[MAX_PATH];
    if (!MultiByteToWideChar(CP_ACP, 0, gameRoot, -1, root, MAX_PATH) ||
        wideLength(root) + 60 >= MAX_PATH)
        return false;
    wsprintfW(path, L"%s\\wof-settings.ini", root);
    return true;
}
static bool readCollectionPreference(WCHAR path[MAX_PATH]) {
    WCHAR filename[MAX_PATH], text[MAX_PATH + 32];
    path[0] = 0;
    if (!collectionSettingsPath(filename))
        return false;
    HANDLE file =
        CreateFileW(filename, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                    0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
    if (file == INVALID_HANDLE_VALUE)
        return false;
    DWORD size = GetFileSize(file, 0), got = 0;
    bool ok = size >= sizeof(settingsPrefix) + 4 && size < sizeof(text) && !(size & 1) &&
              ReadFile(file, text, size, &got, 0) && got == size;
    CloseHandle(file);
    if (!ok)
        return false;
    unsigned prefix = sizeof(settingsPrefix) / sizeof(WCHAR) - 1, n = size / sizeof(WCHAR);
    for (unsigned i = 0; i < prefix; i++)
        if (text[i] != settingsPrefix[i])
            return false;
    if (text[n - 2] != '\r' || text[n - 1] != '\n' || n - prefix - 2 >= MAX_PATH)
        return false;
    for (unsigned i = prefix; i < n - 2; i++)
        if (text[i] < 32)
            return false;
    text[n - 2] = 0;
    wideCopy(path, text + prefix);
    return path[0] != 0;
}
static bool saveCollectionPreference(const WCHAR *path) {
    WCHAR filename[MAX_PATH], temporary[MAX_PATH], text[MAX_PATH + 32], previous[MAX_PATH];
    if (!collectionSettingsPath(filename))
        return false;
    if (readCollectionPreference(previous) && wideEqual(previous, path))
        return true;
    // CREATE_NEW avoids collisions between simultaneously running games.
    HANDLE file = INVALID_HANDLE_VALUE;
    for (unsigned attempt = 0; attempt < 8 && file == INVALID_HANDLE_VALUE; attempt++) {
        wsprintfW(temporary, L"%s.%u-%u.tmp", filename, GetCurrentProcessId(),
                  timeGetTime() + attempt);
        file = CreateFileW(temporary, GENERIC_WRITE, 0, 0, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, 0);
        if (file == INVALID_HANDLE_VALUE && GetLastError() != ERROR_FILE_EXISTS)
            return false;
    }
    if (file == INVALID_HANDLE_VALUE)
        return false;
    wideCopy(text, settingsPrefix);
    wideCopy(text + wideLength(text), path);
    wideCopy(text + wideLength(text), L"\r\n");
    DWORD bytes = wideLength(text) * sizeof(WCHAR), written = 0;
    bool ok =
        WriteFile(file, text, bytes, &written, 0) && written == bytes && FlushFileBuffers(file);
    CloseHandle(file);
    if (ok) {
        // Another game's atomic replacement (or a short-lived external reader)
        // may temporarily deny renaming the destination. Keep our complete temp
        // file and retry, without deleting or truncating the previous settings.
        U32 begun = timeGetTime();
        for (;;) {
            ok = MoveFileExW(temporary, filename,
                             MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0;
            if (ok)
                break;
            DWORD error = GetLastError();
            if ((error != ERROR_SHARING_VIOLATION && error != ERROR_LOCK_VIOLATION &&
                 error != ERROR_ACCESS_DENIED) ||
                timeGetTime() - begun >= 2000)
                break;
            Sleep(10);
        }
    }
    if (!ok)
        DeleteFileW(temporary);
    return ok;
}
static bool chooseCollection(const WCHAR *input, bool remember = false) {
    WCHAR canonical[MAX_PATH];
    U32 total, regular;
    char destination[MAX_PATH];
    if (!validateCollection(input, canonical, &total, &regular))
        return false;
    if (!collectionHistoryPath(canonical, destination)) {
        collectionError = L"Cannot prepare separate puzzle history for this file.";
        return false;
    }
    if (remember && !saveCollectionPreference(canonical)) {
        collectionError =
            L"Cannot save the puzzle-file preference. Check that the game folder is writable.";
        return false;
    }
    wideCopy(selectedCsvPath, canonical);
    lstrcpyA(historyPath, destination);
    collectionTotal = total;
    collectionRegular = regular;
    return true;
}
static void collectionUtf8(char out[MAX_PATH * 3]) {
    out[0] = 0;
    WideCharToMultiByte(CP_UTF8, 0, selectedCsvPath, -1, out, MAX_PATH * 3, 0, 0);
}
static void findWideCsvArgument() {
    const WCHAR *p = GetCommandLineW();
    WCHAR word[MAX_PATH];
    bool next = false;
    while (*p) {
        while (*p == ' ' || *p == '\t')
            p++;
        unsigned n = 0;
        bool quoted = false;
        while (*p && (quoted || (*p != ' ' && *p != '\t'))) {
            if (*p == '"')
                quoted = !quoted;
            else if (n < MAX_PATH - 1)
                word[n++] = *p;
            p++;
        }
        word[n] = 0;
        if (next) {
            wideCopy(argumentCsvPath, word);
            return;
        }
        next = wideEqual(word, L"--puzzles");
    }
}
enum {
    COLLECTION_PATH = 1001,
    COLLECTION_BROWSE,
    COLLECTION_DEFAULT,
    COLLECTION_STATUS,
    COLLECTION_VALIDATE
};
static HWND collectionControl(HWND dialog, const WCHAR *kind, const WCHAR *text, DWORD style, int x,
                              int y, int width, int height, int id) {
    RECT r = {x, y, x + width, y + height};
    MapDialogRect(dialog, &r);
    HWND control = CreateWindowExW(wideEqual(kind, L"EDIT") ? WS_EX_CLIENTEDGE : 0, kind, text,
                                   WS_CHILD | WS_VISIBLE | style, r.left, r.top, r.right - r.left,
                                   r.bottom - r.top, dialog, (HMENU)id, GetModuleHandleA(0), 0);
    SendMessageW(control, WM_SETFONT, SendMessageW(dialog, WM_GETFONT, 0, 0), TRUE);
    return control;
}
static bool collectionDialogValidate(HWND dialog, bool start) {
    WCHAR input[MAX_PATH], canonical[MAX_PATH], status[512];
    U32 total, regular;
    GetDlgItemTextW(dialog, COLLECTION_PATH, input, MAX_PATH);
    bool ok = start ? chooseCollection(input, true)
                    : validateCollection(input, canonical, &total, &regular);
    if (ok) {
        if (start) {
            total = collectionTotal;
            regular = collectionRegular;
        }
        wsprintfW(
            status, L"%u playable puzzles: %u regular, %u bonus.\r\n%s", total, regular,
            total - regular,
            total == regular
                ? L"No BR labels are needed; the bonus round uses regular puzzles."
                : L"Bonus rounds prefer unseen BR puzzles, then fall back to regular puzzles.");
        SetDlgItemTextW(dialog, COLLECTION_STATUS, status);
        if (start)
            EndDialog(dialog, IDOK);
    } else
        SetDlgItemTextW(dialog, COLLECTION_STATUS, collectionError);
    return ok;
}
static INT_PTR CALLBACK collectionDialog(HWND dialog, UINT message, WPARAM wp, LPARAM) {
    if (message == WM_INITDIALOG) {
        collectionControl(dialog, L"STATIC", L"Puzzle file", 0, 10, 10, 310, 12, 0);
        collectionControl(dialog, L"EDIT", L"", WS_TABSTOP | ES_AUTOHSCROLL, 10, 25, 260, 16,
                          COLLECTION_PATH);
        SendMessageW(GetDlgItem(dialog, COLLECTION_PATH), EM_SETLIMITTEXT, MAX_PATH - 1, 0);
        collectionControl(dialog, L"BUTTON", L"Browse...", WS_TABSTOP, 276, 25, 54, 16,
                          COLLECTION_BROWSE);
        collectionControl(
            dialog, L"STATIC",
            L"Choose a CSV in any folder. Each collection has its own shared seen-puzzle history.",
            0, 10, 49, 320, 25, 0);
        collectionControl(dialog, L"STATIC", L"", 0, 10, 78, 320, 38, COLLECTION_STATUS);
        collectionControl(dialog, L"BUTTON", L"Use default", WS_TABSTOP, 10, 124, 68, 18,
                          COLLECTION_DEFAULT);
        collectionControl(dialog, L"BUTTON", L"Validate", WS_TABSTOP, 84, 124, 62, 18,
                          COLLECTION_VALIDATE);
        collectionControl(dialog, L"BUTTON", L"Use this file", WS_TABSTOP | BS_DEFPUSHBUTTON, 183,
                          124, 74, 18, IDOK);
        collectionControl(dialog, L"BUTTON", L"Cancel", WS_TABSTOP, 263, 124, 67, 18, IDCANCEL);
        WCHAR path[MAX_PATH];
        wideCopy(path, collectionMenuPath);
        SetDlgItemTextW(dialog, COLLECTION_PATH, path);
        collectionDialogValidate(dialog, false);
        return TRUE;
    }
    if (message == WM_CLOSE) {
        EndDialog(dialog, IDCANCEL);
        return TRUE;
    }
    if (message != WM_COMMAND)
        return FALSE;
    int id = LOWORD(wp);
    if (id == COLLECTION_PATH && HIWORD(wp) == EN_CHANGE) {
        SetDlgItemTextW(dialog, COLLECTION_STATUS,
                        L"Click Validate or Use this file to check this file.");
        return TRUE;
    }
    if (id == IDCANCEL) {
        EndDialog(dialog, IDCANCEL);
        return TRUE;
    }
    if (id == IDOK || id == COLLECTION_VALIDATE) {
        collectionDialogValidate(dialog, id == IDOK);
        return TRUE;
    }
    if (id == COLLECTION_DEFAULT) {
        WCHAR path[MAX_PATH];
        defaultCsvPath(path);
        SetDlgItemTextW(dialog, COLLECTION_PATH, path);
        collectionDialogValidate(dialog, false);
        return TRUE;
    }
    if (id == COLLECTION_BROWSE) {
        WCHAR path[MAX_PATH], folder[MAX_PATH], before[MAX_PATH];
        GetDlgItemTextW(dialog, COLLECTION_PATH, path, MAX_PATH);
        WCHAR canonical[MAX_PATH], key[MAX_PATH];
        if (canonicalCsvPath(path, canonical, key))
            wideCopy(path, canonical);
        else
            defaultCsvPath(path);
        wideCopy(folder, path);
        int slash = (int)wideLength(folder) - 1;
        while (slash >= 0 && folder[slash] != '\\')
            slash--;
        if (slash >= 0)
            folder[slash] = 0;
        GetCurrentDirectoryW(MAX_PATH, before);
        OPENFILENAMEW picker;
        zero(&picker, sizeof(picker));
        picker.lStructSize = sizeof(picker);
        picker.hwndOwner = dialog;
        picker.lpstrFilter = L"CSV puzzle files (*.csv)\0*.csv\0All files (*.*)\0*.*\0\0";
        picker.lpstrFile = path;
        picker.nMaxFile = MAX_PATH;
        picker.lpstrInitialDir = folder;
        picker.lpstrTitle = L"Choose a puzzle CSV";
        picker.lpstrDefExt = L"csv";
        picker.Flags = OFN_EXPLORER | OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST | OFN_HIDEREADONLY |
                       OFN_DONTADDTORECENT | OFN_NOCHANGEDIR;
        bool chosen = GetOpenFileNameW(&picker) != 0;
        DWORD error = chosen ? 0 : CommDlgExtendedError();
        SetCurrentDirectoryW(before);
        if (chosen) {
            SetDlgItemTextW(dialog, COLLECTION_PATH, path);
            collectionDialogValidate(dialog, false);
        } else if (error)
            SetDlgItemTextW(dialog, COLLECTION_STATUS,
                            L"The file browser could not open that path. Try a shorter path or "
                            L"type the CSV location above.");
        return TRUE;
    }
    return FALSE;
}
static bool showCollectionDialog() {
    // An in-memory classic Win32 dialog keeps the XP compatibility target.
    DWORD storage[256];
    zero(storage, sizeof(storage));
    DLGTEMPLATE *dialog = (DLGTEMPLATE *)storage;
    dialog->style = WS_POPUP | WS_CAPTION | WS_SYSMENU | DS_MODALFRAME | DS_CENTER | DS_SETFONT;
    dialog->cx = 340;
    dialog->cy = 153;
    WORD *p = (WORD *)(dialog + 1);
    *p++ = 0;
    *p++ = 0;
    const WCHAR *title = L"Change puzzle file";
    while ((*p++ = *title++)) {
    }
    *p++ = 9;
    const WCHAR *font = L"MS Shell Dlg";
    while ((*p++ = *font++)) {
    }
    INT_PTR result =
        DialogBoxIndirectParamW(GetModuleHandleA(0), dialog, window, collectionDialog, 0);
    if (result == -1)
        exitCode = 1;
    return result == IDOK;
}
// The game stays paused on its own screen until the player chooses a file.
// Rendering uses the same bitmap font and CGA palette as the native bonus UI.
static void prepareCollectionMenu() {
    if (!readCollectionPreference(collectionMenuPath))
        defaultCsvPath(collectionMenuPath);
    selectedCsvPath[0] = 0;
    collectionTotal = collectionRegular = 0;
    collectionMenuValid = chooseCollection(collectionMenuPath);
}
// Keep/change/exit decisions are separate from launching the modal picker so
// headless checks can exercise the real input path without opening windows.
static int collectionMenuInput(U16 key) {
    U8 ch = (U8)key;
    if (ch == 27)
        return -1;
    if (key == 0x3c00 || ch == 'c' || ch == 'C')
        return 2;
    if (key == 0x3b00 || ch == 13) {
        collectionMenuValid = chooseCollection(collectionMenuPath, true);
        return collectionMenuValid ? 1 : 0;
    }
    return 0;
}
static void collectionDisplay(const WCHAR *wide, char *text, unsigned limit, bool tail = false) {
    unsigned n = wideLength(wide), first = 0;
    if (n > limit && tail)
        first = n - limit;
    unsigned i = 0;
    while (wide[first] && i < limit) {
        WCHAR ch = wide[first++];
        text[i++] = ch >= 32 && ch <= 126 ? (char)ch : '?';
    }
    text[i] = 0;
    if (n > limit && i >= 3) {
        unsigned dot = tail ? 0 : i - 3;
        text[dot] = text[dot + 1] = text[dot + 2] = '.';
    }
}
static void renderCollectionMenu(const U32 palette[4]) {
    if (!collectionMenuActive)
        return;
    pixelRect(0, 198, 640, 202, palette[0]);
    pixelRect(0, 198, 640, 2, palette[1]);
    pixelText("PUZZLE FILE", 24, 212, 2, palette[2]);
    const WCHAR *name = collectionMenuPath;
    for (unsigned i = 0; collectionMenuPath[i]; i++)
        if (collectionMenuPath[i] == '\\' || collectionMenuPath[i] == '/')
            name = collectionMenuPath + i + 1;
    char text[128];
    collectionDisplay(name, text, 37);
    pixelText(text, 24, 238, 2, palette[3]);
    collectionDisplay(collectionMenuPath, text, 74, true);
    pixelText(text, 24, 262, 1, palette[1]);
    if (collectionMenuValid) {
        wsprintfA(text, "%u PUZZLES LOADED", collectionTotal);
        pixelText(text, 24, 282, 1, palette[3]);
    } else {
        collectionDisplay(collectionError, text, 74);
        pixelText(text, 24, 282, 1, palette[2]);
        pixelText("CHOOSE ANOTHER CSV OR FIX THIS FILE AND RETRY.", 24, 294, 1, palette[2]);
    }
    pixelText(collectionMenuValid ? "F1 - KEEP THIS FILE" : "F1 - RETRY THIS FILE", 24, 316, 2,
              palette[3]);
    pixelText("F2 - CHANGE PUZZLE FILE", 24, 346, 2, palette[3]);
    pixelText("ESC - EXIT", 24, 382, 1, palette[2]);
}
static bool showCollectionMenu() {
    prepareCollectionMenu();
    collectionMenuActive = true;
    keyHead = keyTail;
    extendedKey = -1;
    if (forceCollectionMenu && testMode) {
        convertPixels();
        artifact("collection-menu.bin", pixels, sizeof(pixels));
    }
    writeLog("Puzzle collection menu ready");
    bool ok = false;
    while (!stopped) {
        MSG message;
        while (PeekMessageA(&message, 0, 0, 0, PM_REMOVE)) {
            if (message.message == WM_QUIT)
                stopped = true;
            TranslateMessage(&message);
            DispatchMessageA(&message);
        }
        if (stopped)
            break;
        int action = collectionMenuInput(nextKey(true));
        if (action == 1) {
            ok = true;
            break;
        }
        if (action == -1)
            break;
        if (action == 2) {
            if (showCollectionDialog())
                wideCopy(collectionMenuPath, selectedCsvPath);
            // Restore the current file's status after cancelling an invalid trial.
            collectionMenuValid = chooseCollection(collectionMenuPath);
            keyHead = keyTail;
            extendedKey = -1;
        }
        if (window) {
            InvalidateRect(window, 0, FALSE);
            UpdateWindow(window);
        }
        Sleep(10);
    }
    collectionMenuActive = false;
    if (window)
        InvalidateRect(window, 0, FALSE);
    return ok;
}
static bool beginGameCollection() {
    U32 before = timeGetTime();
    if (!beginPrizeGame())
        return false;
    bool ok;
    if (forceCollectionMenu || !testMode && !argumentCsvPath[0])
        ok = showCollectionMenu();
    else {
        WCHAR path[MAX_PATH];
        if (argumentCsvPath[0])
            wideCopy(path, argumentCsvPath);
        else
            defaultCsvPath(path);
        ok = chooseCollection(path, !testMode);
        if (!ok) {
            exitCode = 1;
            if (!headless && !hiddenWindow)
                MessageBoxW(window, collectionError, L"Puzzle collection", MB_OK | MB_ICONERROR);
        }
    }
    // File browsing and validation must not advance gameplay/script timers.
    U32 now = timeGetTime();
    startTime += now - before;
    lastUpdate = frameTime = now;
    timerDebt = 0;
    keyHead = keyTail; // Discard pending input without resetting lifetime key counters.
    extendedKey = -1;
    return ok;
}

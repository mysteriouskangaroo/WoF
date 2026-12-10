// Native bonus prize catalog and presentation; the DOS game still handles input.
#pragma once
struct Prize {
    char name[49];
    U32 value;
};
static Prize prizeChoices[4];
static U64 prizeCount;
static U32 prizeSeed;
static bool fixedPrizeSeed, prizesLoaded, prizeOffered, prizeMenuActive, prizeResultActive, prizeGameStarted;
static U32 prizeCursor, prizeSelected;
static bool prizeAnswerInjected, prizeWasWon, prizeResultAcknowledged;
static U16 prizeCongratulationsNext;
static bool prizeCongratulationsSecond;
static char prizeProbePath[MAX_PATH];
static const char *prizeError;
static char prizeErrorBuffer[512];
static bool prizeFileMissing;
static void resetPrizeRound() {
    prizesLoaded = prizeOffered = prizeMenuActive = prizeResultActive = false;
    prizeCursor = prizeSelected = prizeCount = 0;
    prizeAnswerInjected = prizeWasWon = prizeResultAcknowledged = false;
    prizeCongratulationsNext = 0;
    prizeCongratulationsSecond = false;
}
static bool prizeValue(const char *text, U32 *value) {
    *value = 0;
    if (!text[0])
        return false;
    for (unsigned i = 0; text[i]; i++) {
        if (text[i] < '0' || text[i] > '9' || i >= 6)
            return false;
        *value = *value * 10 + text[i] - '0';
    }
    return *value >= 1 && *value <= 999999;
}
// Diagnostic row count has no 32-bit wrap; avoid a CRT 64-bit division helper.
static void prizeCountText(char text[24], U64 value = prizeCount) {
    char reverse[24];
    unsigned n = 0;
    do {
        U32 high = (U32)(value >> 32), low = (U32)value;
        U32 remainder = high % 10, quotient = 0;
        for (int bit = 31; bit >= 0; bit--) {
            remainder = remainder * 2 + ((low >> bit) & 1);
            quotient <<= 1;
            if (remainder >= 10) {
                remainder -= 10;
                quotient |= 1;
            }
        }
        reverse[n++] = (char)('0' + remainder);
        value = ((U64)(high / 10) << 32) | quotient;
    } while (value);
    unsigned at = 0;
    while (n)
        text[at++] = reverse[--n];
    text[at] = 0;
}
static bool invalidPrize(const char *detail, U64 row = 0) {
    char number[24];
    prizeCountText(number, row);
    if (row)
        wsprintfA(prizeErrorBuffer, "PRIZES.CSV row %s: %s", number, detail);
    else
        wsprintfA(prizeErrorBuffer, "PRIZES.CSV: %s", detail);
    prizeError = prizeErrorBuffer;
    return false;
}
// A seeded name priority lets us retain only four records. Repeated names
// receive the same priority, so they cannot bias the draw or occupy two cards.
// The cutoff only decreases: once discarded, that name cannot qualify later.
static bool prizePriority(HCRYPTPROV provider, U32 seed, const char *name, U8 out[20]) {
    HCRYPTHASH hash = 0;
    DWORD size = 20;
    bool ok = CryptCreateHash(provider, CALG_SHA1, 0, 0, &hash) &&
              CryptHashData(hash, (BYTE *)&seed, sizeof(seed), 0) &&
              CryptHashData(hash, (const BYTE *)name, length(name), 0) &&
              CryptGetHashParam(hash, HP_HASHVAL, out, &size, 0) && size == 20;
    if (hash)
        CryptDestroyHash(hash);
    return ok;
}
static int comparePrizePriority(const U8 left[20], const char *leftName, const U8 right[20],
                                const char *rightName) {
    for (unsigned i = 0; i < 20; i++) {
        if (left[i] != right[i])
            return left[i] < right[i] ? -1 : 1;
    }
    return lstrcmpA(leftName, rightName); // Deterministic even for a hash collision.
}
static bool loadPrizes(const char *path, U32 seed) {
    static CsvReader reader;
    zero(&reader, sizeof(reader));
    reader.held = -2;
    reader.file = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING,
                              FILE_ATTRIBUTE_NORMAL, 0);
    prizeFileMissing = false;
    if (reader.file == INVALID_HANDLE_VALUE) {
        DWORD error = GetLastError();
        prizeFileMissing = error == ERROR_FILE_NOT_FOUND || error == ERROR_PATH_NOT_FOUND;
        return invalidPrize("Cannot open the prize catalog for reading.");
    }
    HCRYPTPROV provider = 0;
    if (!CryptAcquireContextW(&provider, 0, 0, PROV_RSA_FULL, CRYPT_VERIFYCONTEXT)) {
        CloseHandle(reader.file);
        prizeError = "Windows could not initialize the prize draw.";
        return false;
    }
    Prize sample[4];
    U8 priorities[4][20];
    U64 count = 0, row = 0;
    unsigned filled = 0;
    U32 random = seed ^ 0x50525a31;
    bool header = false, ok = true;
    int nameColumn = -1, valueColumn = -1, delimiter = 2;
    int first = reader.get();
    if (first == 0xef) {
        if (reader.get() != 0xbb || reader.get() != 0xbf)
            ok = invalidPrize("Invalid UTF-8 byte-order mark.");
    } else
        reader.unget(first);
    while (ok && delimiter != 0) {
        row++;
        char name[256] = {0}, value[256] = {0}, field[256];
        int column = 0;
        bool any = false;
        do {
            bool bad = false;
            if (!csvField(&reader, field, &bad, &delimiter)) {
                ok = invalidPrize("Malformed CSV; check quoting and delimiters.", row);
                break;
            }
            any |= field[0] != 0;
            if (!header) {
                if (bad) {
                    ok = invalidPrize("Column headers must use printable ASCII.", row);
                    break;
                }
                if (!lstrcmpA(field, "PRIZE") || !lstrcmpA(field, "NAME")) {
                    if (nameColumn != -1) {
                        ok = invalidPrize("Use only one PRIZE (or NAME) column.", row);
                        break;
                    }
                    nameColumn = column;
                }
                if (!lstrcmpA(field, "VALUE")) {
                    if (valueColumn != -1) {
                        ok = invalidPrize("Use only one VALUE column.", row);
                        break;
                    }
                    valueColumn = column;
                }
            } else if (column == nameColumn || column == valueColumn) {
                if (bad) {
                    ok = invalidPrize(column == nameColumn
                                          ? "Prize names must use printable ASCII and at most 48 characters."
                                          : "VALUE must be a whole-dollar integer from 1 to 999999.", row);
                    break;
                }
                lstrcpyA(column == nameColumn ? name : value, field);
            }
            if (++column > 256) {
                ok = invalidPrize("Too many CSV columns (maximum 256).", row);
                break;
            }
        } while (delimiter == 1);
        if (!ok)
            break;
        if (!any)
            continue;
        if (!header) {
            header = nameColumn >= 0 && valueColumn >= 0;
            ok = header || invalidPrize("Required columns are PRIZE (or NAME) and VALUE.", row);
            continue;
        }
        Prize record;
        zero(&record, sizeof(record));
        if (!name[0]) {
            ok = invalidPrize("Prize name is empty.", row);
            break;
        }
        if (length(name) > 48) {
            char detail[128];
            wsprintfA(detail, "Prize name is %d characters; maximum is 48: %.64s", length(name), name);
            ok = invalidPrize(detail, row);
            break;
        }
        if (!prizeValue(value, &record.value)) {
            ok = invalidPrize("VALUE must be a whole-dollar integer from 1 to 999999.", row);
            break;
        }
        count++;
        bool repeated = false;
        for (unsigned i = 0; i < filled; i++)
            repeated |= lstrcmpA(sample[i].name, name) == 0;
        if (repeated)
            continue; // First value for a normalized name wins.
        U8 priority[20];
        if (!prizePriority(provider, seed, name, priority)) {
            ok = false;
            prizeError = "Windows could not complete the prize draw.";
            break;
        }
        unsigned slot = filled;
        if (filled == 4) {
            slot = 0;
            for (unsigned i = 1; i < 4; i++)
                if (comparePrizePriority(priorities[i], sample[i].name, priorities[slot],
                                         sample[slot].name) > 0)
                    slot = i;
            if (comparePrizePriority(priority, name, priorities[slot], sample[slot].name) >= 0)
                continue;
        } else
            filled++;
        lstrcpyA(record.name, name);
        sample[slot] = record;
        copy(priorities[slot], priority, sizeof(priority));
    }
    CryptReleaseContext(provider, 0);
    CloseHandle(reader.file);
    if (!ok)
        return false;
    if (reader.error)
        return invalidPrize("Could not read the complete prize catalog.", row);
    if (!header)
        return invalidPrize("Required columns are PRIZE (or NAME) and VALUE.");
    if (filled < 4)
        return invalidPrize("Include at least four distinct prize names.");
    // Sort by priority first so CSV order cannot affect the displayed draw.
    for (unsigned i = 0; i < 4; i++)
        for (unsigned j = i + 1; j < 4; j++)
            if (comparePrizePriority(priorities[i], sample[i].name, priorities[j], sample[j].name) >
                0) {
                Prize swap = sample[i];
                sample[i] = sample[j];
                sample[j] = swap;
                U8 priority[20];
                copy(priority, priorities[i], 20);
                copy(priorities[i], priorities[j], 20);
                copy(priorities[j], priority, 20);
            }
    // Shuffle the four priorities for random display positions.
    for (unsigned i = 3; i; i--) {
        random = random * 1664525u + 1013904223u;
        U32 j = random % (i + 1);
        Prize swap = sample[i];
        sample[i] = sample[j];
        sample[j] = swap;
    }
    copy(prizeChoices, sample, sizeof(sample));
    prizeCount = count;
    return true;
}
// Read and validate the entire catalog before play, retaining only the draw.
// Gameplay never reopens the file, so edits cannot invalidate an ongoing game.
static bool preparePrizes() {
    if (prizesLoaded)
        return true;
    char path[MAX_PATH];
    wsprintfA(path, "%s\\prizes.csv", gameRoot);
    if (!loadPrizes(path, fixedPrizeSeed
                              ? prizeSeed
                              : timeGetTime() ^ GetCurrentProcessId() ^ readm(0x46c, 4))) {
        if (!prizeFileMissing) {
            char message[1024];
            wsprintfA(message, "%s\r\n\r\n%s\r\n\r\nFix the catalog and restart the game.", path, prizeError);
            writeLog(message);
            exitCode = 1;
            if (!headless && !hiddenWindow)
                MessageBoxA(window, message, "Prize catalog error", MB_OK | MB_ICONERROR);
            return false;
        }
        // Older installations can still play until their optional catalog is installed.
        const char *names[4] = {"LUXURY BEDROOM SET", "AMERICAN SPORTS CAR", "17 FOOT FISHING BOAT",
                                "DREAM VACATION"};
        const U32 values[4] = {8000, 10500, 9750, 11200};
        for (int i = 0; i < 4; i++) {
            lstrcpyA(prizeChoices[i].name, names[i]);
            prizeChoices[i].value = values[i];
        }
        prizeCount = 4;
        writeLog("No prizes.csv; using the original four prizes.");
    }
    prizesLoaded = true;
    char count[24], message[128];
    prizeCountText(count);
    wsprintfA(message, "Validated %s prize rows before gameplay; bonus draw is ready.", count);
    writeLog(message);
    prizeCursor = prizeSelected = 0;
    return true;
}
static bool beginPrizeGame() {
    // The first game uses the draw already validated at application startup.
    // Later games reload before collection selection or any puzzle/history claim.
    if (prizeGameStarted)
        resetPrizeRound();
    prizeGameStarted = true;
    return preparePrizes();
}
// Replace the original 20-character prize copy on the congratulations screen.
// Its 50-byte local buffer holds the <=48-character CSV name plus two NULs.
// Repeat the verified near text call for a second centered line when needed.
static void drawPrizeCongratulations() {
    U32 stack = linear(c.s[SS], (U16)reg(SP, 2));
    if (c.ip == 0x2375) {
        if (!prizeCongratulationsNext) {
            prizeCongratulationsSecond = false;
            return;
        }
        writem(stack + 2, prizeCongratulationsNext, 2);
        writem(stack + 8, readm(stack + 8, 2) + 8, 2);
        prizeCongratulationsNext = 0;
        prizeCongratulationsSecond = true;
        c.ip = 0x2372;
    } else if (!prizeCongratulationsSecond) {
        const char *name = prizeChoices[prizeSelected].name;
        int size = length(name), first = size;
        if (size > 32) {
            first = 32;
            if (name[first] != ' ') {
                int space = first;
                while (space && name[space] != ' ')
                    space--;
                if (space >= size - 32)
                    first = space;
            }
        }
        int next = first;
        while (name[next] == ' ')
            next++;
        U16 offset = (U16)readm(stack + 2, 2);
        U32 text = linear(c.s[DS], offset);
        copy(mem + text, name, first);
        mem[text + first] = 0;
        if (next < size) {
            prizeCongratulationsNext = offset + first + 1;
            copy(mem + text + first + 1, name + next, size - next + 1);
            if (readm(stack + 8, 2) == 160)
                writem(stack + 8, 158, 2); // Leave the total at baseline 175 clear.
        }
    }
    U32 font = linear(c.s[DS], 0x77f0 + readm(stack, 2) * 0x70);
    U32 text = linear(c.s[DS], readm(stack + 2, 2));
    int width = 0;
    for (int i = 0; i < 32 && mem[text + i]; i++)
        width += mem[text + i] == ' ' ? mem[font + 12] : mem[font + 6] + mem[font + 13];
    writem(stack + 6, (320 - width) / 2 + 1, 2);
}
// Pause at the original result-to-champions boundary. Pump Windows input and
// paint the result without executing CPU instructions or accumulating IRQs.
static bool acknowledgePrizeResult() {
    MSG message;
    while (PeekMessageA(&message, 0, 0, 0, PM_REMOVE)) {
        if (message.message == WM_QUIT)
            stopped = true;
        TranslateMessage(&message);
        DispatchMessageA(&message);
    }
    keyHead = keyTail;
    extendedKey = -1;
    writem(0x2ef30 + 0x2756, 0, 2);
    writem(0x2ef30 + 0x2758, 0, 2);
    if (testMode) {
        // Match the physical queue flush: inputs scheduled before this prompt
        // cannot dismiss it or leak into the following menu.
        while (scriptIndex < scriptCount && scriptTimes[scriptIndex] <= timeGetTime() - startTime)
            scriptIndex++;
        convertPixels();
        artifact("prize-result.bin", pixels, sizeof(pixels));
    }
    if (window) {
        InvalidateRect(window, 0, FALSE);
        UpdateWindow(window);
    }
    while (!stopped) {
        while (PeekMessageA(&message, 0, 0, 0, PM_REMOVE)) {
            if (message.message == WM_QUIT)
                stopped = true;
            TranslateMessage(&message);
            DispatchMessageA(&message);
        }
        if (stopped)
            break;
        if (nextKey(true)) {
            prizeResultAcknowledged = true;
            break;
        }
        if (testMode && scriptIndex < scriptCount &&
            scriptTimes[scriptIndex] <= timeGetTime() - startTime) {
            scriptIndex++;
            prizeResultAcknowledged = true;
            break;
        }
        if (testMode && timeGetTime() - startTime >= timeoutMs) {
            stopped = true;
            exitCode = 2;
            writeLog("Prize result acknowledgement timed out");
            break;
        }
        Sleep(10);
    }
    prizeResultActive = false;
    keyHead = keyTail; // Acknowledgement cannot also choose a champions-menu item.
    extendedKey = -1;
    timerDebt = 0;
    lastUpdate = frameTime = timeGetTime();
    if (window)
        InvalidateRect(window, 0, FALSE);
    return !stopped;
}
static void prizeMoney(char text[24], U32 value) {
    if (value >= 1000)
        wsprintfA(text, "$%u,%03u", value / 1000, value % 1000);
    else
        wsprintfA(text, "$%u", value);
}
static void prizeNameLines(const char *name, int x, int y, int columns, int scale, U32 color) {
    unsigned at = 0;
    for (int line = 0; name[at] && line < 5; line++) {
        char text[49];
        unsigned n = 0;
        while (name[at + n] && n < (unsigned)columns)
            n++;
        if (name[at + n] && name[at + n] != ' ') {
            unsigned space = n;
            while (space && name[at + space] != ' ')
                space--;
            if (space)
                n = space;
        }
        copy(text, name + at, n);
        text[n] = 0;
        pixelText(text, x, y + line * 8 * scale, scale, color);
        at += n;
        while (name[at] == ' ')
            at++;
    }
}
static void renderPrizes(const U32 palette[4]) {
    if (prizeMenuActive) {
        pixelRect(0, 0, 640, 400, palette[0]);
        pixelText("CHOOSE YOUR BONUS PRIZE", 144, 16, 2, palette[3]);
        for (unsigned i = 0; i < 4; i++) {
            int x = i % 2 ? 328 : 16, y = i / 2 ? 220 : 54;
            U32 color = palette[i == prizeCursor ? 1 : 2];
            pixelRect(x, y, 296, 2, color);
            pixelRect(x, y + 148, 296, 2, color);
            pixelRect(x, y, 2, 150, color);
            pixelRect(x + 294, y, 2, 150, color);
            char money[24], title[32];
            prizeMoney(money, prizeChoices[i].value);
            wsprintfA(title, "%s%u  %s", i == prizeCursor ? ">" : " ", i + 1, money);
            pixelText(title, x + 12, y + 12, 2, color);
            prizeNameLines(prizeChoices[i].name, x + 12, y + 42, 17, 2, palette[3]);
        }
        pixelText("UP/DOWN - SELECT    ENTER - CONFIRM", 184, 384, 1, palette[1]);
    } else if (prizeResultActive) {
        pixelRect(0, 202, 640, 198, palette[0]);
        bool won = prizeWasWon;
        pixelText(won ? "BONUS PRIZE WON!" : "BONUS PRIZE NOT WON", 24, 212, 2,
                  palette[won ? 1 : 2]);
        prizeNameLines(prizeChoices[prizeSelected].name, 24, 244, 37, 2, palette[3]);
        char money[24], text[64];
        prizeMoney(money, prizeChoices[prizeSelected].value);
        wsprintfA(text, "PRIZE VALUE %s", money);
        pixelText(text, 24, 300, 2, palette[3]);
        U32 player = readm(0x2ef30 + 0x7ce6, 2);
        if (player < 3) {
            wsprintfA(text, "YOUR TOTAL $%u", readm(0x2ef30 + 0x28b0 + player * 4, 4));
            pixelText(text, 24, 334, 2, palette[1]);
        }
        pixelText("PRESS A KEY TO CONTINUE", 24, 382, 1, palette[2]);
    }
}
static bool awardPrize() {
    U32 player = readm(0x2ef30 + 0x7bae, 2);
    if (player >= 3 || prizeSelected >= 4) {
        host_fault("Invalid bonus-prize winner or selection");
        return false;
    }
    U32 address = 0x2ef30 + 0x28b0 + player * 4, total = readm(address, 4),
        value = prizeChoices[prizeSelected].value;
    if (total > 0x7fffffffu - value) {
        host_fault("Bonus prize would overflow the game total");
        return false;
    }
    writem(address, total + value, 4);
    setreg(BX, player * 4, 2);
    c.ip = 0x32a0; // Skip original 3248..329B hard-coded ADD/ADC; keep its cleanup.
    return true;
}

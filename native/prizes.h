// Native bonus prize catalog and presentation; the DOS game still handles input.
#pragma once
struct Prize {
    char name[49];
    U32 value;
};
static Prize prizeChoices[4], prizeRows[10000];
static U32 prizeBuckets[32768], prizeCount, prizeSeed;
static bool fixedPrizeSeed, prizesLoaded, prizeMenuActive, prizeResultActive;
static U32 prizeCursor, prizeSelected;
static bool prizeAnswerInjected, prizeWasWon;
static char prizeProbePath[MAX_PATH];
static const char *prizeError;
static void resetPrizeRound() {
    prizesLoaded = prizeMenuActive = prizeResultActive = false;
    prizeCursor = prizeSelected = prizeCount = 0;
    prizeAnswerInjected = prizeWasWon = false;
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
static bool loadPrizes(const char *path, U32 seed) {
    static CsvReader reader;
    zero(&reader, sizeof(reader));
    reader.held = -2;
    reader.file = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, 0, OPEN_EXISTING,
                              FILE_ATTRIBUTE_NORMAL, 0);
    prizeError = "PRIZES.CSV needs PRIZE (or NAME),VALUE, 4..10,000 unique names of at most 48 "
                 "ASCII characters, and whole-dollar values 1..999999.";
    if (reader.file == INVALID_HANDLE_VALUE)
        return false;
    zero(prizeBuckets, sizeof(prizeBuckets));
    Prize sample[4];
    U32 count = 0, random = seed ^ 0x50525a31;
    bool header = false, ok = true;
    int nameColumn = -1, valueColumn = -1, delimiter = 2;
    int first = reader.get();
    if (first == 0xef) {
        if (reader.get() != 0xbb || reader.get() != 0xbf)
            ok = false;
    } else
        reader.unget(first);
    while (ok && delimiter != 0) {
        char name[256] = {0}, value[256] = {0}, field[256];
        int column = 0;
        bool any = false;
        do {
            bool bad = false;
            if (!csvField(&reader, field, &bad, &delimiter)) {
                ok = false;
                break;
            }
            any |= field[0] != 0;
            if (!header) {
                if (bad) {
                    ok = false;
                    break;
                }
                if (!lstrcmpA(field, "PRIZE") || !lstrcmpA(field, "NAME")) {
                    if (nameColumn != -1) {
                        ok = false;
                        break;
                    }
                    nameColumn = column;
                }
                if (!lstrcmpA(field, "VALUE")) {
                    if (valueColumn != -1) {
                        ok = false;
                        break;
                    }
                    valueColumn = column;
                }
            } else if (column == nameColumn || column == valueColumn) {
                if (bad) {
                    ok = false;
                    break;
                }
                lstrcpyA(column == nameColumn ? name : value, field);
            }
            if (++column > 256) {
                ok = false;
                break;
            }
        } while (delimiter == 1);
        if (!ok)
            break;
        if (!any)
            continue;
        if (!header) {
            header = nameColumn >= 0 && valueColumn >= 0;
            ok = header;
            continue;
        }
        Prize record;
        zero(&record, sizeof(record));
        if (!name[0] || length(name) > 48 || !prizeValue(value, &record.value) || count == 10000) {
            ok = false;
            break;
        }
        U32 hash = 2166136261u;
        for (unsigned i = 0; name[i]; i++)
            hash = (hash ^ (U8)name[i]) * 16777619u;
        hash &= 32767;
        while (prizeBuckets[hash] && lstrcmpA(prizeRows[prizeBuckets[hash] - 1].name, name))
            hash = (hash + 1) & 32767;
        if (prizeBuckets[hash]) {
            ok = false;
            prizeError =
                "PRIZES.CSV contains a repeated prize name. Give each prize a unique name.";
            break;
        }
        lstrcpyA(record.name, name);
        prizeRows[count] = record;
        prizeBuckets[hash] = count + 1;
        U32 slot = count++;
        if (count > 4) {
            random = random * 1664525u + 1013904223u;
            slot = random % count;
        }
        if (slot < 4)
            sample[slot] = record;
    }
    CloseHandle(reader.file);
    if (!ok || !header || count < 4)
        return false;
    // Shuffle the reservoir so even a four-row file has random display positions.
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
static bool beginPrizeRound() {
    if (prizesLoaded)
        return true;
    char path[MAX_PATH];
    wsprintfA(path, "%s\\prizes.csv", gameRoot);
    if (!loadPrizes(path, fixedPrizeSeed
                              ? prizeSeed
                              : timeGetTime() ^ GetCurrentProcessId() ^ readm(0x46c, 4))) {
        if (GetFileAttributesA(path) != INVALID_FILE_ATTRIBUTES) {
            host_fault(prizeError);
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
    prizeCursor = prizeSelected = 0;
    return true;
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

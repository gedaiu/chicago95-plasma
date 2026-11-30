// Reference fixture for Windows 95 through Windows 7. The layout header is generated from controls.json.
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0500
#include <windows.h>
#include <commctrl.h>
#include "layout.h"

static int dpi;
static HWND main_window, inactive_window;
static HFONT font;
static HWND sample_entry, hover_button;
static RECT control_bounds[sizeof(controls) / sizeof(controls[0])];
static HINSTANCE instance;

static int logical(int value) { return MulDiv(value, dpi, 96); }

static HWND child(const char *cls, const char *text, DWORD ex, DWORD style, int x, int y, int w, int h) {
    HWND hwnd = CreateWindowExA(ex, cls, text, WS_VISIBLE | WS_CHILD | style, x, y, w, h, main_window, NULL,
                                instance, NULL);
    SendMessage(hwnd, WM_SETFONT, (WPARAM)font, TRUE);
    return hwnd;
}

static void control(const struct Control *c) {
    int x = logical(c->x), y = logical(c->y), w = logical(c->x + c->w) - x, h = logical(c->y + c->h) - y;
    DWORD style = !lstrcmpA(c->state, "disabled") ? WS_DISABLED : 0;
    HWND item = NULL, buddy = NULL;
    if (!lstrcmpA(c->kind, "button")) {
        if (!lstrcmpA(c->state, "toggled"))
            style |= BS_AUTOCHECKBOX | BS_PUSHLIKE;
        if (!lstrcmpA(c->state, "default"))
            style |= BS_DEFPUSHBUTTON;
        item = child("BUTTON", "Button", 0, style, x, y, w, h);
        if (!lstrcmpA(c->state, "toggled"))
            SendMessage(item, BM_SETCHECK, BST_CHECKED, 0);
        if (!lstrcmpA(c->state, "pressed"))
            SendMessage(item, BM_SETSTATE, TRUE, 0);
    } else if (!lstrcmpA(c->kind, "entry") || !lstrcmpA(c->kind, "text-area")) {
        if (!lstrcmpA(c->state, "password"))
            style |= ES_PASSWORD;
        if (!lstrcmpA(c->state, "read-only"))
            style |= ES_READONLY;
        if (!lstrcmpA(c->kind, "text-area"))
            style |= ES_MULTILINE;
        item =
            child("EDIT", !lstrcmpA(c->state, "empty") ? "" : "Sample", WS_EX_CLIENTEDGE, style, x, y, w, h);
    } else if (!lstrcmpA(c->kind, "checkbox") || !lstrcmpA(c->kind, "radio")) {
        item = child("BUTTON", !lstrcmpA(c->state, "labelled") ? "Option" : "", 0,
                     style | (!lstrcmpA(c->kind, "radio") ? BS_RADIOBUTTON : BS_3STATE), x, y, w, h);
        SendMessage(item, BM_SETCHECK,
                    !lstrcmpA(c->state, "mixed") ? BST_INDETERMINATE : lstrcmpA(c->state, "off") != 0, 0);
    } else if (!lstrcmpA(c->kind, "combo")) {
        item = child("COMBOBOX", "", 0, style | CBS_DROPDOWNLIST, x, y, w, h * 4);
        SendMessageA(item, CB_ADDSTRING, 0, (LPARAM) "First");
        SendMessage(item, CB_SETCURSEL, 0, 0);
    } else if (!lstrcmpA(c->kind, "spin")) {
        buddy = child("EDIT", "42", WS_EX_CLIENTEDGE, style | ES_NUMBER, x, y, w, h);
        item = child(UPDOWN_CLASSA, "", 0, style | UDS_ALIGNRIGHT | UDS_SETBUDDYINT, x + w - logical(16), y,
                     logical(16), h);
        SendMessage(item, UDM_SETBUDDY, (WPARAM)buddy, 0);
        SendMessage(item, UDM_SETPOS, 0, 42);
    } else if (!lstrcmpA(c->kind, "progress")) {
        item = child(PROGRESS_CLASSA, "", 0, !lstrcmpA(c->state, "vertical") ? PBS_VERTICAL : 0, x, y, w, h);
        SendMessage(item, PBM_SETPOS,
                    (!lstrcmpA(c->state, "half") || !lstrcmpA(c->state, "vertical")) ? 50
                    : !lstrcmpA(c->state, "full")                                    ? 100
                                                                                     : 0,
                    0);
    } else if (!lstrcmpA(c->kind, "scrollbar")) {
        SCROLLINFO info = {sizeof(SCROLLINFO), SIF_RANGE | SIF_PAGE | SIF_POS, 0, 99, 20, 25, 0};
        item = child("SCROLLBAR", "", 0, style | (!lstrcmpA(c->state, "vertical") ? SBS_VERT : SBS_HORZ), x,
                     y, w, h);
        SetScrollInfo(item, SB_CTL, &info, TRUE);
    } else if (!lstrcmpA(c->kind, "slider")) {
        item = child(TRACKBAR_CLASSA, "", 0,
                     style | TBS_NOTICKS | (!lstrcmpA(c->state, "vertical") ? TBS_VERT : 0), x, y, w, h);
        SendMessage(item, TBM_SETPOS, TRUE, 25);
    } else if (!lstrcmpA(c->kind, "group")) {
        item = child("BUTTON", "Options", 0, style | BS_GROUPBOX, x, y, w, h);
    } else if (!lstrcmpA(c->kind, "tabs")) {
        TCITEMA tab = {0};
        tab.mask = TCIF_TEXT;
        item = child(WC_TABCONTROLA, "", 0, 0, x, y, w, h);
        tab.pszText = "General";
        SendMessageA(item, TCM_INSERTITEMA, 0, (LPARAM)&tab);
        tab.pszText = "Details";
        SendMessageA(item, TCM_INSERTITEMA, 1, (LPARAM)&tab);
        SendMessage(item, TCM_SETCURSEL, !lstrcmpA(c->state, "second"), 0);
    } else if (!lstrcmpA(c->kind, "list")) {
        item = child("LISTBOX", "", WS_EX_CLIENTEDGE, LBS_NOINTEGRALHEIGHT, x, y, w, h);
        SendMessageA(item, LB_ADDSTRING, 0, (LPARAM) "Selected");
        SendMessage(item, LB_SETCURSEL, 0, 0);
    } else if (!lstrcmpA(c->kind, "menu-bar")) {
        HMENU bar = CreateMenu();
        const char *labels[] = {"&File", "&Edit", "&View", "&Help"};
        for (unsigned i = 0; i < 4; i++) {
            HMENU popup = CreatePopupMenu();
            AppendMenuA(popup, MF_STRING, 1, "Item");
            AppendMenuA(bar, MF_POPUP, (UINT_PTR)popup, labels[i]);
        }
        SetMenu(main_window, bar);
        DrawMenuBar(main_window);
        // The native menu belongs to the non-client area. Record its live position relative to the client.
        RECT first, last;
        GetMenuItemRect(main_window, bar, 0, &first);
        GetMenuItemRect(main_window, bar, 3, &last);
        RECT *box = &control_bounds[c - controls];
        box->left = first.left;
        box->top = first.top;
        box->right = last.right;
        box->bottom = last.bottom;
        MapWindowPoints(NULL, main_window, (POINT *)box, 2);
        return;
    } else if (!lstrcmpA(c->kind, "toolbar")) {
        item = child(TOOLBARCLASSNAMEA, "", 0,
                     CCS_NOPARENTALIGN | CCS_NORESIZE | CCS_NODIVIDER | TBSTYLE_FLAT, x, y, w, h);
        SendMessage(item, TB_BUTTONSTRUCTSIZE, sizeof(TBBUTTON), 0);
        const char *labels[] = {"Back", "Next", "Open"};
        for (int i = 0; i < 3; i++) {
            TBBUTTON button = {0};
            button.iBitmap = I_IMAGENONE;
            button.idCommand = 100 + i;
            button.fsState = i == 1 ? 0 : TBSTATE_ENABLED;
            button.fsStyle = BTNS_AUTOSIZE;
            // TB_ADDSTRING expects a double-NUL-terminated list, including for one string.
            char text[12] = {0};
            lstrcpyA(text, labels[i]);
            button.iString = SendMessageA(item, TB_ADDSTRINGA, 0, (LPARAM)text);
            SendMessageA(item, TB_ADDBUTTONSA, 1, (LPARAM)&button);
        }
    } else if (!lstrcmpA(c->kind, "tree")) {
        item = child(WC_TREEVIEWA, "", WS_EX_CLIENTEDGE,
                     TVS_HASLINES | TVS_LINESATROOT | TVS_HASBUTTONS | TVS_SHOWSELALWAYS, x, y, w, h);
        TVINSERTSTRUCTA node = {0};
        node.hParent = TVI_ROOT;
        node.hInsertAfter = TVI_LAST;
        node.item.mask = TVIF_TEXT;
        node.item.pszText = "Folder";
        HTREEITEM folder = (HTREEITEM)SendMessageA(item, TVM_INSERTITEMA, 0, (LPARAM)&node);
        node.hParent = folder;
        node.item.pszText = "Document";
        HTREEITEM document = (HTREEITEM)SendMessageA(item, TVM_INSERTITEMA, 0, (LPARAM)&node);
        SendMessage(item, TVM_EXPAND, TVE_EXPAND, (LPARAM)folder);
        SendMessage(item, TVM_SELECTITEM, TVGN_CARET, (LPARAM)document);
    } else if (!lstrcmpA(c->kind, "table")) {
        item = child(WC_LISTVIEWA, "", WS_EX_CLIENTEDGE, LVS_REPORT, x, y, w, h);
        LVCOLUMNA column = {0};
        column.mask = LVCF_TEXT | LVCF_WIDTH;
        column.pszText = "Name";
        column.cx = logical(120);
        SendMessageA(item, LVM_INSERTCOLUMNA, 0, (LPARAM)&column);
        column.pszText = "Type";
        column.cx = logical(120);
        SendMessageA(item, LVM_INSERTCOLUMNA, 1, (LPARAM)&column);
        LVITEMA row = {0};
        row.mask = LVIF_TEXT;
        row.pszText = "Document";
        SendMessageA(item, LVM_INSERTITEMA, 0, (LPARAM)&row);
        row.iSubItem = 1;
        row.pszText = "File";
        SendMessageA(item, LVM_SETITEMTEXTA, 0, (LPARAM)&row);
    } else if (!lstrcmpA(c->kind, "status-bar")) {
        item = child(STATUSCLASSNAMEA, "", 0, CCS_NOPARENTALIGN | CCS_NORESIZE, x, y, w, h);
        int parts[] = {logical(330), -1};
        SendMessage(item, SB_SETPARTS, 2, (LPARAM)parts);
        SendMessageA(item, SB_SETTEXTA, 0, (LPARAM) "Ready");
        SendMessageA(item, SB_SETTEXTA, 1, (LPARAM) "1 item");
    } else if (!lstrcmpA(c->kind, "separator")) {
        item = child("STATIC", "", 0, SS_ETCHEDHORZ, x, y, w, h);
    } else if (!lstrcmpA(c->kind, "label")) {
        item = child("STATIC", "Sample", 0, style | SS_CENTERIMAGE, x, y, w, h);
    }
    if (!item)
        ExitProcess(2);
    if (!lstrcmpA(c->kind, "entry") && !lstrcmpA(c->state, "text"))
        sample_entry = item;
    if (!lstrcmpA(c->kind, "button") && !lstrcmpA(c->state, "rest"))
        hover_button = item;
    RECT *bounds = &control_bounds[c - controls];
    GetWindowRect(item, bounds);
    if (buddy) {
        RECT edit_bounds;
        GetWindowRect(buddy, &edit_bounds);
        UnionRect(bounds, bounds, &edit_bounds);
    }
    MapWindowPoints(NULL, main_window, (POINT *)bounds, 2);
}

static LRESULT CALLBACK window_proc(HWND hwnd, UINT message, WPARAM w, LPARAM l) {
    if (message == WM_PAINT && hwnd == main_window) {
        PAINTSTRUCT paint;
        HDC dc = BeginPaint(hwnd, &paint);
        RECT r = {0, 0, logical(5), logical(5)};
        HBRUSH brush = CreateSolidBrush(RGB(255, 0, 255));
        FillRect(dc, &r, brush);
        DeleteObject(brush);
        EndPaint(hwnd, &paint);
        return 0;
    }
    if (message == WM_KEYDOWN && w == VK_F2) {
        if (hwnd == main_window) {
            ShowWindow(inactive_window, SW_SHOW);
            SetForegroundWindow(inactive_window);
        } else {
            ShowWindow(inactive_window, SW_HIDE);
            SetForegroundWindow(main_window);
        }
        return 0;
    }
    if (message == WM_KEYDOWN && w == VK_F3 && hwnd == main_window) {
        RECT button;
        GetWindowRect(hover_button, &button);
        SetCursorPos((button.left + button.right) / 2, (button.top + button.bottom) / 2);
        SetFocus(sample_entry);
        SendMessage(sample_entry, EM_SETSEL, 0, -1);
        return 0;
    }
    if (message == WM_DESTROY)
        PostQuitMessage(0);
    return DefWindowProcA(hwnd, message, w, l);
}

// Get the actual DWM state from the guest without a load-time dependency on newer Windows.
static int composition_enabled(void) {
    typedef HRESULT(WINAPI * CompositionEnabled)(BOOL *);
    HMODULE dwm = LoadLibraryA("dwmapi.dll");
    if (!dwm)
        return 0;
    CompositionEnabled query = (CompositionEnabled)GetProcAddress(dwm, "DwmIsCompositionEnabled");
    BOOL enabled = FALSE;
    return query && SUCCEEDED(query(&enabled)) && enabled;
}

void __stdcall start(void) {
    WNDCLASSA cls = {0};
    MSG msg;
    HDC dc;
    RECT r, client;
    POINT origin = {0, 0};
    char line[200];
    DWORD bytes;
    HANDLE file;
    int glass = composition_enabled();
    InitCommonControls();
    instance = GetModuleHandleA(NULL);
    cls.lpfnWndProc = window_proc;
    cls.hInstance = instance;
    cls.hCursor = LoadCursor(NULL, IDC_ARROW);
    cls.hbrBackground = (HBRUSH)(COLOR_BTNFACE + 1);
    cls.lpszClassName = "ControlGallery";
    RegisterClassA(&cls);
    dc = GetDC(NULL);
    dpi = GetDeviceCaps(dc, LOGPIXELSX);
    ReleaseDC(NULL, dc);
    font = (HFONT)GetStockObject(DEFAULT_GUI_FONT);
    r = (RECT){0, 0, logical(CLIENT_WIDTH), logical(CLIENT_HEIGHT)};
    AdjustWindowRectEx(&r, WS_OVERLAPPEDWINDOW, VIEWS_PAGE, 0);
    if (glass) {
        WNDCLASSA matte = {0};
        matte.lpfnWndProc = DefWindowProcA;
        matte.hInstance = instance;
        matte.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
        matte.lpszClassName = "GalleryBackdrop";
        RegisterClassA(&matte);
        HWND backdrop = CreateWindowExA(WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE, matte.lpszClassName, "",
                                        WS_POPUP, 0, 0, GetSystemMetrics(SM_CXSCREEN),
                                        GetSystemMetrics(SM_CYSCREEN), NULL, NULL, instance, NULL);
        ShowWindow(backdrop, SW_SHOWNOACTIVATE);
        UpdateWindow(backdrop);
    }
    main_window = CreateWindowExA(0, cls.lpszClassName, "Controls", WS_OVERLAPPEDWINDOW, 16, 12,
                                  r.right - r.left, r.bottom - r.top, NULL, NULL, instance, NULL);
    for (unsigned i = 0; i < sizeof(controls) / sizeof(controls[0]); i++)
        control(&controls[i]);
    inactive_window = CreateWindowExA(WS_EX_TOOLWINDOW, cls.lpszClassName, "Inactive probe", WS_POPUP, 0, 0,
                                      2, 2, NULL, NULL, instance, NULL);
    ShowCursor(FALSE);
    SetCursorPos(GetSystemMetrics(SM_CXSCREEN) - 8, GetSystemMetrics(SM_CYSCREEN) - 8);
    ShowWindow(main_window, SW_SHOW);
    SetForegroundWindow(main_window);
    SetFocus(main_window);
    UpdateWindow(main_window);
    GetWindowRect(main_window, &r);
    GetClientRect(main_window, &client);
    ClientToScreen(main_window, &origin);
    wsprintfA(line, "%d %d %d %d %d %d %d %d %d\r\n", dpi, r.left, r.top, r.right, r.bottom, origin.x,
              origin.y, client.right, client.bottom);
    file = CreateFileA("A:\\LAYOUT.TXT", GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    if (file != INVALID_HANDLE_VALUE) {
        WriteFile(file, line, lstrlenA(line), &bytes, NULL);
        for (unsigned i = 0; i < sizeof(controls) / sizeof(controls[0]); i++) {
            RECT box = control_bounds[i];
            wsprintfA(line, "%s/%s %d %d %d %d\r\n", controls[i].kind, controls[i].state, box.left, box.top,
                      box.right - box.left, box.bottom - box.top);
            WriteFile(file, line, lstrlenA(line), &bytes, NULL);
        }
        wsprintfA(line, "composition %d\r\n", glass);
        WriteFile(file, line, lstrlenA(line), &bytes, NULL);
        FlushFileBuffers(file);
        CloseHandle(file);
    }
    while (GetMessageA(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageA(&msg);
    }
    ExitProcess(0);
}

# UI/UX Spec Sheet

Status: Active · Date: 2026-12-11 · Platform: Kali rolling 2026.4, Xfce/X11, GTK 3.24, Python 3

**Design idea:** a note is *paper on the desktop*. Notes ignore the system theme and always look like paper. Everything that is a tool (Trash, Settings, menus) follows the system theme (`Kali-Dark`). Every choice is judged by the product test: does it make a reminder harder to miss or easier to write?

---

## 1. Principles → UI rules

| Principle | UI rule |
|---|---|
| Visible at a glance | High-contrast ink, large comfortable type, six distinct colours, state markers that are never hidden |
| Zero-friction capture | New note opens focused with the caret blinking; no title, no buttons needed to type |
| Never lose a note | No "save" UI. Trash is visible and undoable. Blur never deletes or alters text |
| Stay out of the way | Resting note = paper and text only; controls appear on demand; no focus theft |
| Keyboard-first | Every control has a shortcut, shown in its tooltip |

---

## 2. Visual language

### 2.1 Colour tokens (notes)
Ink is fixed `#1e1e1e` on every note regardless of system theme. Header = black at 8% over the note colour. Border = black at 14%.

| Name | Paper | Header (computed) | Ink contrast on paper | on header |
|---|---|---|---|---|
| yellow (default) | `#FFF3A3` | `#EADF95` | 14.8:1 | 12.3:1 |
| pink | `#FFC8DD` | `#EAB8CB` | 11.6:1 | 9.7:1 |
| green | `#C8EFC5` | `#B8DBB5` | 13.2:1 | 11.0:1 |
| blue | `#C4E0FF` | `#B4CEEA` | 12.3:1 | 10.3:1 |
| purple | `#DCCBFF` | `#CABAEA` | 11.1:1 | 9.3:1 |
| orange | `#FFD6A5` | `#EAC497` | 12.2:1 | 10.2:1 |

Muted ink (placeholder, secondary text) `#4A4A4A`, at least 5.9:1 on every paper.
Selection highlight: black at 18% over paper, not the system accent.
Focus ring on header controls: 2px `#1e1e1e` outline, 2px offset.

### 2.2 Theme isolation (required)
`Kali-Dark` must not leak into notes. Every note widget sets explicit `color`, `background-color` **and** `background-image: none`, scoped under `.desknote-note` and applied per note window's style context, not screen-wide. `TrashWindow`, `SettingsWindow` and popovers use the unmodified system theme.

### 2.3 Typography
| Role | Stack | Size |
|---|---|---|
| Note body (default) | `Cantarell, Lato, "DejaVu Sans", sans-serif` | 11.5pt, line-height 1.4 |
| Note body (monospace option) | `Hack, "Fira Code", "DejaVu Sans Mono", monospace` | 11pt, line-height 1.4 |
| Rolled-up first line | body font | same size, single line, ellipsis |
| Tooltips, tool windows | system UI font | system size |

Font family (Sans/Mono) and size (10–16pt, default 11.5) are **global settings**, not per note.

### 2.4 Shape and depth
- Corner radius: 8px (compositing on); 0 when off
- Border: 1px, black 14%
- Shadow: `0 2px 8px` black 25% (compositing on only); none when off
- Inner padding: 12px sides/bottom, 8px under header
- Header height: 24px
- Default size: 320 × 300 px; Minimum size: 180 × 110 px
- Resize from any edge/corner (7px perimeter) or bottom-right grip (18 × 18 px, three diagonal lines in muted ink at 50%)

### 2.5 Icons
Adwaita symbolic icons, recoloured to ink via CSS (`-gtk-icon-style: symbolic`, 14px icon in a 24px hit area):
- Colour: filled circle in the note's colour, black 20% ring (`Ctrl+1…6`)
- Pin on top: `view-pin-symbolic` (`Ctrl+P`)
- Blur: `view-conceal-symbolic` / `view-reveal-symbolic` (`Ctrl+B`)
- Delete: `edit-delete-symbolic` (`Ctrl+W`)

---

## 3. Note anatomy, styles & states
- **Note styles (Settings → Appearance):**
  - **Paper (default):** Warm paper palette, auto-hiding header controls (120 ms fade-in on hover/focus, 400 ms fade-out on leave), resting 12px state markers, Cairo bar-mask blur overlay.
  - **Classic:** Classic pastels (`#fff7a8`, `#ffc9de`, `#c9f2c7`, `#c7e2ff`, `#e0ccff`, `#ffd9ae`), always-visible header controls, soft `text-shadow` blur.
  - **Glass:** Pure GTK 3 clear translucent tinted glass (`22%` fill + diagonal sheen + specular border), auto-hiding header controls, frosted-glass blur veil.
- Header layout: `[●]` (Colour) on the left; `[📌]` (Pin), `[👁]` (Blur), `[🗑]` (Delete) on the right; non-intrusive `+` (New note) and `⋮` (menu with Formatting, Bring forward, Trash, Settings, Quit) in the bottom-left footer.
- **Draggable anywhere:** Dragging from the header, footer, or anywhere inside the body (click-drag ≥ 6px) moves the note; use `Shift+Drag` or double-click to select text.
- **Text formatting:** Comfortable line spacing (`3px` above/below), live Markdown-lite styling (`**bold**`, `*italic*`, `` `code` ``, `[x]` strikethrough), clickable `[ ]`/`[x]` checklists, and `Enter` auto-continuation for lists (`- `, `* `, `- [ ] `).
- Empty note shows placeholder "Type a reminder…" in muted ink; disappears on first keystroke and is never saved.
- Blur reveals on 300 ms hover (default) or click-only per global setting, hides 800 ms after leave or on focus-out.
- Peek (`Super+Shift+N`) raises all notes without stealing keyboard focus; `Esc` lowers them.
- Rolled up: height = header + one line (~52px), first line with ellipsis, not editable until expanded (`Ctrl+R` or double-click header).

---

## 4. Tray, Trash & Settings
- **Tray (`AyatanaAppIndicator3`):** New note (`Super+N`), Bring notes forward (`Super+Shift+N`), Trash (n), Settings…, Quit.
- **Trash window:** 420 × 480, system theme, `Esc` closes, coloured dot, 2-line preview (obscured if blurred until row hover), age & days remaining (warning colour + text when ≤ 3 days), Restore (`Enter`) and Delete forever (`Shift+Delete`).
- **Settings window:** 440px wide, single page, system theme, immediate apply. Shortcuts (press-a-key capture), Appearance (default colour, Sans/Mono, 10–16pt + live preview), Blur (hover vs click only), Startup switch, About.

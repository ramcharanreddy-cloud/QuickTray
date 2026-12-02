# QuickTray v1.1 --- Finalized Design Guide

Status: reconstructed design specification from the project's approved design discussions. This is the intended design, not a claim that every component is implemented. Use it as the reference for future implementation; do not restart design exploration without approval.

## 1. Design principles

Premium minimal Windows utility; satin glass, restrained depth, soft solid/contour icon family, fluid purposeful motion. Preserve the floating tray, manual resizing, native file operations and clipboard history. No automatic docking, repositioning or collapse. Use Segoe UI Variable with Segoe UI fallback, procedural Qt painting, bounded caches and existing dependencies. No decorative idle animation, bundled fonts, videos or texture assets.

## 2. Main tray and toolbar

-   Single unified toolbar: logo, Files / Clipboard segmented navigation, flexible space, Add files, Add folders, Stack, divider, More. Refresh lives in More. File actions are contextual; stack is available in Files and enabled when appropriate.
-   Tray radius 14 px; toolbar height 38; action targets 30; icons 16; logo 22; outer spacing 8; control gap 4; control radius 7.
-   Navigation labels 12 px, inactive weight 400, active 600. Sliding selection pill 200 ms. Incoming content transition 180 ms, originally specified with 5 px translation. Contextual controls 160 ms.
-   Narrow layouts use icon navigation and compact controls without clipping or losing actions. Preserve manual horizontal and vertical resizing.
-   Tooltips: delay 450 ms, entrance 120, exit 90, offset 6, text 12; screen-aware placement; suppress during drag.
-   Toolbar press scale 91%, logo hover 106%, logo press 94%. Logo click collapses; drag moves tray.

## 3. File content

-   Horizontal row of file cards by default; additional rows when vertically expanded. Preserve existing scrolling and resize behavior. Cards are borderless at rest; hover and selection introduce restrained surfaces, not permanent heavy boxes.
-   Approved target minimum card width 80 px, thumbnail height 56, preview area up to 72 × 56, card radius 7, content spacing 8, thumbnail-to-label gap 6. Exact total card height requires integration validation; do not treat experimental 96 × 100 geometry as approved.
-   Real image previews preserve aspect ratio and transparency; coordinated file-type illustrations and native fallback for other files. Cache thumbnails within a bounded budget.
-   Persistent centered filename (11 px) and muted size or folder type (10 px); single-line middle ellipsis preserving extension; full filename in tooltip.
-   Selection: subtle accent tint and 1 px outline; independent keyboard focus. No redundant checkmark or layout shift. Hover 120 ms, press 97% over 90 ms, release/selection 140 ms, deselection 120 ms. Image-only lift 3 px over 180 ms.
-   Context menu: Open, Copy, Show in Explorer, Remove from tray (not disk); preserve supported existing actions.
-   Arrival: 220 ms, opacity entrance, scale 94→100%, Y 7→0; exit 160 ms, fade, Y −4, scale 94%. Rearrangement 160 ms; batch stagger 35 ms capped at 140 ms. No startup stagger.
-   Empty state: 30 px icon, "Your tray is empty", "Drag files or folders here"; primary 12, secondary 10, gap 7, target minimum content height 116. Entrance 180, exit 140; no idle motion or automatic resizing.
-   Scrollbar: 4 px overlay, reveal 120 ms, idle delay 800, fade 180; no reserved space where feasible.

## 4. Image stacking

-   Soft fan within one file-card slot. Two images show two previews; three or more show at most three. Front angle 0°, middle +11°, rear −12°; offset 7 px; scales front 100%, middle 94%, rear 91%. Radius 5, subtle border and depth; rear subdued.
-   Natural image silhouettes, no forced backing for transparent PNGs. Standard fan frame about 56 × 43; preview area 72 × 56. Thumbnail replacement crossfade 120 ms.
-   Neutral floating count at lower right: height 16, padding 4, radius 6, 10 px semibold tabular numerals, 99+ cap; count tooltip and metadata. Count change crossfade 140 ms.
-   Hover spread: 3 px horizontally, 2 px upward, rear/middle angles approximately −17°/+16°, front lifts 1 px. Expand hover 220, return 180. Preserve stable hit targets.
-   Unfold into individual image slots in the same tray, not a gallery, popup or extra panel. Preserve existing expansion layout, tray bounds and position. Duration 300 ms, per-image stagger 25 capped at 100; no bounce.
-   Whole-fan drag pickup 105%, source dim to 35%, reserved slot, count feedback. Pickup 120, success 180, cancel 140. Preserve native copy/move semantics as supported.

## 5. Clipboard

-   Horizontal newest-first cards, target 116 × 108 px, padding 8, gap 8, radius 7. Quiet surface, subtle border, no individual resting shadow.
-   Content-aware text, image, link and reliably detected code previews. Images preserve aspect ratio/transparency. Links use accent; code uses monospace only when reliably identified. Original clipboard data remains intact.
-   Content 11 px, type/time 10, line height 1.45; text max three lines with end ellipsis; URL domain/final path; preserve code whitespace.
-   Inline morphing search, same toolbar height, autofocus, Escape/clear restores normal state. Expand 200, collapse 160, focus 120, results 140 ms.
-   Permanent Pause/Resume beside Search before More, including expanded search. Target 30, icon 16, radius 7. Press 90, icon transition 160, release 140. Paused history remains accessible; no new capture; no whole-interface dimming.
-   Copy/Remove actions appear on hover/focus/selection beside timestamp, also in context menu. Targets 24, icons 14, radius 5, gap 2; reveal 120, hide 100; no layout shift. Remove history only.
-   Whole card lift 3 px; precision selected outline/tint; card press 97%, action press 91%. Copy success check replaces Copy; "Copied" replaces timestamp; reveal 180, hold 1000, return 160; repeat restarts; no sound/confetti.
-   Empty: "Your clipboard is empty" / "Copy something to get started". No results: "No matching entries" / "Try a different search", Clear search action. Paused empty: "Resume monitoring to capture entries". Icon 30, primary 12, secondary 10. Entry 180 with 3 px motion, exit 140.
-   Arrival 220, scale 94%, Y 7; exit 160, rearrange 180. Scrollbar 4 with reveal 120, idle 800, fade 180. Preserve browsing viewport.

## 6. Orb

-   Soft cushion 50 × 50 px, radius 19.5, centered logo 28. No auto docking or resizing. Floating satin surface, upper-left light, 1 px edge, contact shadow 0/2/5 and ambient 0/9/22 (illustrative).
-   Illustrative dark gradient #53545e / #35363f / #292a32; light #ffffff / #f0f0f4 / #dcdce5. Hover lift 2 px, scale 103%, brightness +8; press 94%. Surface 120, lift 180, exit 160, press 90, release 140.
-   Drag pickup 105% over 120 ms, release 180; logo and badge move together. No rotation, momentum, snap or accidental expansion. Exact final release position.
-   Expand: horizontal 320 ms, vertical 260 from 45 ms, radius 19.5→14 over 320, logo 28→22 over 280, toolbar fade 160 from 140, content 250 from 150; stagger 25 capped, total 400. Restore saved bounds and state.
-   Collapse: content fade 100 with Y +5 and scale 96%; toolbar 100; vertical 220 from 20, horizontal 240 from 60; radius and logo 280; total 300. Smooth reversal intended; reduced motion immediate or simple fade.

## 7. Notifications

-   Satin enamel badge top-right overlap 4 px, minimum width and height 17, radius 8.5, padding 4, text 10 semibold tabular, 1 px border. White numerals; original red palette retained; illustrative gradient #e58b8e / #d45b60 / #b9474c, border #ffffff70.
-   Width 180 ms, numeral 160, opacity .25→1, Y 3→0; 99+ display with actual count retained. No replay for unchanged count.
-   Arrival 220 ms, opacity 0→1, scale .65→1.08→1. Repeated arrival pulse 1→1.035→1 over 240, cooldown 500; coalesce and suppress during drag. Clear 160, opacity 1→0, scale 1→.75; interruptible. Preserve existing unread and expanded-state logic.

## 8. Settings and menus

-   Persistent sidebar 128 px, row 34, icon 16, gap 8, row gap 4, padding 8, radius 7. Active 600, inactive 400, label 12. Sliding selection 200; label 140; hover 120, press 97%/90, release 140.
-   Grouped quiet rows: minimum height 54, padding 12, radius 8, label 12 medium, description 11 regular, gap 4, group spacing 20; separator 1. Controls right-aligned, wrap when narrow. No row motion/shadow.
-   Switch 34 × 20, radius 10, thumb 12, travel 14, clearance 3, hit target 44 × 32. Off recessed, on accent, neutral thumb. Track 160, thumb 200, press thumb 12→15 over 90, release 140.
-   System/Light/Dark visual choice cards with selected accent outline/tint. Live tray-only opacity slider: range 50--100%, provisional default 90%; track 9, thumb 20, hit area 32, value 12; hover 110%, press 120%. No duplicate preview, Apply button or whole-window opacity. Orb unaffected.
-   Buttons height 32, radius 7, label 12 medium. Keycaps 22, radius 4, label 11. Primary accent only where necessary; destructive warning. Live settings, no Save/Apply. Shortcut recording behavior is proposed, not a newly approved shortcut feature.
-   Settings heading 18/600, section 11/600, label 12/500, description 11/400, value 12/500; content padding 16, section gap 8, line height 1.45. Opening 220 (opacity, scale 96→100, Y 8→0), closing 160; category exit 90, entrance 180 with Y 5.
-   More and orb context menus retain Settings and Exit; Refresh in More; Collapse/Expand as appropriate. Preserve existing Hide and system-tray actions. Distinguish Collapse, Close settings and Exit application. Protect active operations when necessary; no unnecessary confirmation.

## 9. Materials, colors and typography

  Token        Dark      Light
  ------------ --------- ---------
  Surface      #232427   #f8f8f9
  Foreground   #f5f5fa   #22222b
  Muted        #a5a5ad   #686878
  Border       #505156   #c7c9cf
  Hover        #37383c   #e5e7eb
  Selected     #48494d   #d4dce8
  Menu         #292a2e   #ffffff

-   Material hierarchy: canvas (files), quiet (clipboard/settings), tactile (controls), structural (tray/settings), floating (orb/menu/tooltips), enamel (status). Precision 1 px edges, independent 2 px focus, quiet separators 12% opacity. No animated reflections.
-   Upper-left satin gradient approximately 150°, highlight at 0%, base at 48%, shade at 100%. Frosted blur 18 and saturation .85 were illustrative design targets, not verified native implementation. Native blur experiment was abandoned; preserve lightweight fallback and readable opaque foreground.
-   Same geometry in both themes; target contrast 4.5:1 text, 3:1 nontext (not yet measured). System theme follows OS. Theme transition 180 ms, preserving state.
-   Segoe UI Variable / Segoe UI. Heading 18, navigation/label 12, body 11, metadata 10, tooltip 12. Weights 400/500/600. Spacing 2/4/6/8/12/16/20 px.

## 10. Brand and icons

-   Preserve original opposing curved frame, layered cards and notched tray. Brand palette #5842E1, #9980F6, #F65AA5, #282945, #F5F4FC. Balanced 256 master, frame 26; full-color primary, simplified small sizes, monochrome fallback only as needed.
-   Gradient targets: violet #7561ed→#5842e1→#4934d1; lavender #b09aff→#9980f6→#7963df; pink #ff8ac1→#f65aa5→#dc398b; middle #aa99ff→#9180f5→#7964e4; pearl #ffffff→#f5f4fc→#dddced; tray #414361→#282945→#1d2039. White highlights 2 px, opacity .35/.45.
-   Logo sizes: toolbar 22, orb 28, settings 20, system 16, app 48. ICO sizes 16/24/32/48/64/128/256. Small-size optical corrections remain a target. SVG master not bundled at runtime.
-   Unified rounded contour icons, 24 px master, 1.8 stroke, rounded caps/joins, theme-adaptive monochrome, restrained functional accent. Toolbar 16/30 target; clipboard 14/24; settings 16. Distinct Close X and Exit door/arrow. Wordmark QuickTray, Segoe UI Variable 500, illustrative tracking −1.1 at 30.

## 11. Shared motion and accessibility

  Curve         Cubic Bézier
  ------------- ----------------
  Standard      (.2,.8,.2,1)
  Entrance      (.16,1,.3,1)
  Exit          (.4,0,1,1)
  Spatial       (.2,.85,.25,1)
  Contraction   (.3,.7,.2,1)

Timing tokens (ms): instant 0, press 90, hover 120, release/selection 140, exit 160, lift 180, standard 200, arrival 220, stack 300, orb expand 400, collapse 300, tooltip delay 450, scrollbar idle 800, copy hold 1000, badge cooldown 500.

-   Elapsed-time animation, interruptible from current visual state, latest target wins; cancel obsolete callbacks. Velocity continuity where supported. No bounce except badge arrival. Stop timers when settled or hidden.
-   Priority: direct manipulation \> latest user action \> functional updates \> feedback \> decoration. Interaction state: disabled \> dragging \> pressed \> hovered \> resting; selection/focus independent.
-   Smoothed drag tracking without lag; exact release position, no docking/snap/momentum. Native input remains responsive. Incoming predictive placeholder preserves existing visible content; enter 180, leave 150, success 180, cancel 140; outgoing source dim 35%, reserved slot, native prohibited cursor, multi-item count. Placeholder-to-thumbnail crossfade 120.
-   Windows reduced-motion preference: immediate state changes, direct tracking, no stagger/lift/pulse; retain functional feedback. Keyboard access, accessible names, focus, DPI and multi-monitor validation. Target smooth 60/120 Hz where supported, not a measured guarantee.

## 12. Integration, roadmap and acceptance

Preserve native pickers, file/folder handling, drag in/out, clipboard search/copy/pause, stacking, tray/orb dragging, resize, notification clearing, persistence, settings, hide/restore and clean exit. Cancelled picker changes nothing; reject invalid drops; unavailable file and thumbnail fallback; no false copy success; no results guidance; rapid transitions retarget safely.

Roadmap: 01 baseline; 02 design foundation; 03 brand/icons; 04 motion; 05 tray/toolbar; 06 files/stack; 07 clipboard; 08 orb/notifications; 09 settings/menus; 10 integration; 11 optimization/regression; 12 release.

### Historical implementation status and deviations

The following records describe earlier development checkpoints, not the current release state.

-   Phase 05 committed at `c986b74` on `feature/v1.1`; user reported 40/40 component and regression checks passed. Incoming content fade is implemented without original 5 px movement or seamless reversal. Satin surface opacity .90 is provisional; readability remains a concern.
-   Phase 06 experimental file-card changes are uncommitted and visually rejected. Do not promote experimental dimensions or screenshots into the approved specification. Preserve horizontal file-card flow and same-tray stack expansion.
-   Controlled benchmark Phase 04 → Phase 05: RAM 78.21→117.80 MiB, private memory 36.57→51.61 MiB, handles 412→1064. Short-term stable, cause unresolved. Optimization deferred to Phase 11 by agreement. Phase 05 EXE 2,310,720 bytes; distribution 101,494,394 bytes. Active FPS/GPU and long-term leaks not verified.
-   Acceptance: actual screenshots at narrow/standard/expanded sizes in both themes; functional regression; no clipping, overlap, background readability problems or unexpected movement. Benchmark build size, startup, memory, handles, idle CPU and active motion before release. No new dependencies or unnecessary duplicate ZIPs. Keep working Git checkpoints.

## Reference status

This guide consolidates the recorded approved specifications and separates illustrative targets, implementation deviations and unresolved issues. It is not a verbatim export of the original design approval screens; those screens were not available for direct comparison during preparation. Any ambiguous geometry or visual detail should be checked against the original approval before changing source code.

## 13. Approved menu refinement

- More: Settings, Refresh files, Exit QuickTray.
- Orb context menu: Expand tray, Settings, Hide QuickTray, Exit QuickTray.
- Refresh files is disabled in Clipboard mode.
- Tray logo click collapses the tray.
- Orb left-click expands the tray.
- Preserve system-tray hide and restore functionality.
- Preserve clipboard clearing outside the More menu.
- Both menus share styling and monitor-aware positioning.

## 14. Approved clipboard clearing

- Clear clipboard history is available in clipboard context
  menus and Settings > Maintenance.
- Both locations reuse the same clearing handler.
- Bulk clearing requires confirmation.
- Settings uses the existing destructive button style.
- No additional toolbar button or More menu action.


## Soft Surface message dialogs

Approved: 360 logical px standard, 300 compact where possible, adaptive height; 40 px tinted semantic tile, 23 px icon, 16 px padding, 12 px gap, 72 x 32 px buttons, 7 px radius, tinted footer. Yes/No with No default; OK for other messages. System/light/dark themes, native pickers unchanged. Entrance 220 ms, content fade 180 ms, glare 450 ms, exit 160 ms; reduced motion disables decorative animation. Native title bar retained in initial implementation; scale, translation, press animation and watched-folder styling remain pending verification and implementation.

### Historical dialog refinement implementation

Custom frameless message header, rounded mask, 8 px entrance/exit translation, animated button press/release, watched-folder accent and reduced-motion switch behavior implemented pending Windows validation. Full window scale animation remains deferred to avoid reflow. Native pickers and settings layout retained.

### Final dialog rendering implementation

- Soft Surface dialogs use a stationary, fully opaque window.
- Entrance and exit transitions animate internal message content.
- Native window opacity and translation animations are disabled
  to prevent Windows rendering flicker.
- Rounded corners, custom title bar, semantic icons, Glare Hover
  and button press feedback are retained.
- Parent window flags remain unchanged during Soft Surface dialogs.
- Reduced-motion support and native file pickers are preserved.
- Opening and button-click flicker fixes passed user runtime verification.
- Full-window scaling remains deferred.

## Current release preparation status

The v1.1 application has completed local functional testing.
The selected public distribution is the offline Windows installer.

Earlier phase records are retained for historical reference.
They must not be interpreted as the current implementation status.

The approved design specifications above remain unchanged.
Local functional testing does not establish complete visual,
performance or clean-machine validation of every design target.

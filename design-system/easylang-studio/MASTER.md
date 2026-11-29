# EasyLang Studio design system

Desktop-first workspace for one operator. The design system was generated using the installed UI UX Pro Max search with density 8, variance 2 and motion 1. The brief was a quiet local video production workspace. The generator proposed accessible typography and dense navigation alongside video landing-page styling. This workspace adopts the dense patterns and accessible hierarchy and follows the product contract for layout and color.

## Foundations

- Theme: warm paper `#f5f4ef`, light surface `#fffefa`, text `#202c2b`, secondary text `#53605a`, muted teal action `#175b52`.
- Semantic text: success `#23604a`, warning `#734712`, failure `#8e3028`. Use visible status labels. Focus uses a 3px `#126d9c` outline.
- Typography: bundled Noto Sans, system backup and 16px base. Use 14px for secondary production data, and tabular numerals for timings.
- Spacing: 4, 8, 12, 16, 24 and 32px. Reserve 6–10px corner radii for controls and panels. Plain rules separate dense lists.
- Interaction: keyboard-native links, buttons, fieldsets, inputs and details. Controls with explicit names and a minimum 44px height. Keep motion to native feedback. Suppress indeterminate animation when reduced motion is enabled.

## Layout

- Projects uses a project list with status, last updated and next action.
- Production leads with the current stage and one primary recovery or next-step link. Actual counts appear only when the stage measures units. Delivery status is separate for each requested file.
- Assets uses a scene list, one preview and the matching narration and translation. Image prompts, version controls and corrections expand as needed.
- Outputs identifies each file by source and keeps the native export explicit. Settings groups dependency health and local configuration.
- Streamed updates use a bounded polling interval. Repeat live announcements are avoided. Logs, prompts and version history start collapsed.
- Use real lesson illustrations in review. The interface uses local assets, no external fonts or analytics.

Implemented tokens live in `static/production.css`.

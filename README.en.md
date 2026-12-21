# Qingshi

**English** | [简体中文](README.md)

Qingshi is a family-centric app for recording and passing down memories. A freely expandable family tree connects family members, life events, and shared memories, with AI assistance to help organize and tell each person's story.

It runs on WeChat Mini Program, H5, and native apps from a single codebase.

---

## Core Features

### 1. Family Tree

- **Relationship canvas**: Displays family relationships on a canvas with zoom, pan, auto-centering, and return-to-root.
- **On-demand expansion**: Expand or collapse parent and child families, switch between multiple child families, and show or hide siblings, so even complex structures stay readable.
- **Multiple family structures**: Supports multi-child and blended families.
- **Person cards**: Cards are styled by gender; managed members carry a marker; tapping a card opens the person menu.
- **Person menu**: View profile, view career timeline, AI avatar, edit relationships, family-tree privacy settings, and generate a replacement invitation code.
- **Edit relationships**: Inspect current relationships as a graph, add or remove members, and send join requests.
- **Themes**: Canvas themes include rice-paper brown, starry sky, ink green, emerald, and rose gold; card materials include wood, bronze, jade slip, dark jade, and bamboo slip.
- **Invitations**: Invite relatives via QR code or invitation link.

### 2. Career Timeline

- **Career timeline**: Records a person's important events in chronological order.
- **Event management**: Create, edit, and view career events with location, images, and tags.
- **Visibility levels**: Set a visibility scope per event to control which relatives can see it.
- **Co-experiencers**: Add co-experiencers to an event to preserve a shared memory.
- **AI interview input**: A guided conversation helps users recall and automatically organizes memories into career events.
- **Career sharing**: Generate a share page or QR code from selected career content.

### 3. AI Assistant and AI Avatar

- **AI assistant**: A global chat entry for questions and analysis about family members and career content.
- **AI avatar**: Create a configurable AI avatar for a person, define its identity and personality, and chat with it to learn about that person.

### 4. Organizations

- **My organizations**: Create, search, and favorite organizations; view organizations you created or joined.
- **Organization tree**: Displays members and hierarchy as a tree with expand/collapse, zoom, and pan.
- **Member management**: Invite, remove, edit relationships, and set member labels.
- **Organization privacy**: Control the visibility of organization information and member careers.

### 5. Discover

- **Time capsule**: Write to the future, set an opening time, and let the recipient open it when it is due.
- **Infinite canvas**: Freely upload images, arrange positions, draw connections, jump quickly, and report content.
- **Personal homepage**: Create, publish, review, and browse personal homepages with view statistics.
- **Virtual users**: Manage virtual personas used for demonstration and onboarding.

### 6. Profile

- Registration, login, profile completion, phone binding, and SMS verification.
- **Message center**: Family add/remove requests, organization invitations, event co-participation, storage and moderation receipts.
- **Account resources**: View storage quota, redeem codes, and top up online.
- **Storage album**: Manage uploaded photos and files.
- **Guides and agreements**: Built-in usage guide, privacy policy, and user agreement.

---

## Highlights

- **Visualized relationships**: Both family trees and organizations use zoomable canvases.
- **Privacy controls**: Member visibility, event visibility, and organization privacy are tiered.
- **AI-assisted recording**: Interview-style input and AI avatars make recording and storytelling easier.
- **Consistent across platforms**: One codebase for WeChat Mini Program, H5, and apps.
- **Chinese aesthetics**: Rice paper, wood, bronze, jade, and bamboo themes suit the tone of family records.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | uni-app + Vue 3 (WeChat Mini Program / H5 / App) |
| Backend | Python FastAPI + MongoDB |
| Storage and media | Alibaba Cloud OSS, content moderation, speech synthesis and recognition |
| AI | LLM chat, AI avatars, AI interviews |

## Project Structure

```
核心代码/
├─ pages/          # Pages (career, family tree, AI, discover, profile, messages, etc.)
├─ components/     # Shared components (relationship graph, theme switcher, etc.)
├─ composables/    # Composition functions
├─ utils/          # Request, cache, upload, speech, and other utilities
├─ static/         # Images, icons, card textures, and other static assets
├─ backend/        # FastAPI backend service
├─ pages.json      # Page and subpackage configuration
└─ manifest.json   # App configuration
```

## Local Development

Frontend (uni-app + Vue 3): open the project in HBuilderX and run it in a browser (H5) or WeChat DevTools. Run `npm install` before the first run.

Backend:

```bash
cd backend
pip install -r requirements.txt
uvicorn app:app --reload
```

Backend configuration is injected through environment variables. For local development, configure the database, OSS, and platform credentials in `backend/.env`; `.env` is never committed. See `backend/.env.example` for the full variable list.

## Version

Current tag: `20261203`

## License

Released under the MIT License. See [LICENSE](LICENSE) for details.
Third-party notices are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

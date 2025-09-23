# Dreamsmith MVP Data Model Requirements

This document consolidates the MVP data model for Dreamsmith. It is provider- and vendor-agnostic. It focuses on the minimum needed to support: Basic and Advanced authoring, Story Map references, image generation references, book assembly, and export.

## Scope

- MVP excludes: real-time collaboration, WebSockets, complex version control, batch processing, and advanced policies.
- Provider-agnostic: LLM and image generation providers are pluggable.

## Core Entities

1. User
   - id (UUID)
   - email
   - display_name
   - created_at, updated_at

2. Story
   - id (UUID)
   - user_id (FK → User)
   - title
   - description (short synopsis)
   - reading_level (optional string)
   - mode ("basic" | "advanced")
   - created_at, updated_at

3. Conversation
   - id (UUID)
   - story_id (FK → Story)
   - user_id (FK → User)
   - messages (stored separately, see Message)
   - created_at, updated_at

4. Message
   - id (UUID)
   - conversation_id (FK → Conversation)
   - role ("user" | "assistant" | "system")
   - content (text)
   - metadata (JSON; provider tokens, etc.)
   - created_at

5. Page
   - id (UUID)
   - story_id (FK → Story)
   - page_number (int)
   - text (string or structured rich text JSON)
   - layout (JSON; placement hints)
   - created_at, updated_at

6. Image
   - id (UUID)
   - story_id (FK → Story)
   - page_id (nullable FK → Page)
   - prompt (string)
   - style_hint (nullable string)
   - provider (string; e.g., "sd-webui", "replicate", etc.)
   - provider_ref (string; file path or remote URL)
   - metadata (JSON; generation params)
   - created_at

7. StyleProfile (MVP-light)
   - id (UUID)
   - user_id (FK → User)
   - name
   - description (optional)
   - style_prompt (string)  
   - created_at, updated_at

8. StoryElement (Story Map minimal)
   - id (UUID)
   - story_id (FK → Story)
   - type ("character" | "setting" | "artifact" | "theme")
   - name
   - summary (text)
   - attributes (JSON; flexible fields like age, palette, rules)
   - created_at, updated_at

9. ElementLink (optional, MVP-friendly)
   - id (UUID)
   - story_id (FK → Story)
   - from_element_id (FK → StoryElement)
   - to_element_id (FK → StoryElement)
   - relation (string; e.g., "appears_with", "owns", "located_in")
   - created_at

10. Collection (optional, simple gallery grouping)
   - id (UUID)
   - user_id (FK → User)
   - name
   - description (optional)
   - created_at, updated_at

11. CollectionImage (junction)
   - collection_id (FK → Collection)
   - image_id (FK → Image)
   - notes (optional)
   - added_at

## Relationships

- User 1—* Story
- Story 1—* Page
- Story 1—* Image (some images linked to Page)
- Story 1—* StoryElement
- Conversation 1—* Message; Conversation belongs to a Story
- StyleProfile can be applied ad hoc via style_prompt; explicit linkage (Story ↔ StyleProfile) is optional in MVP

## Suggested Minimal API Resources

- POST /stories, GET /stories, GET /stories/{id}, PATCH /stories/{id}
- POST /stories/{id}/pages, GET /stories/{id}/pages
- POST /stories/{id}/images (body: prompt, style_hint, page_id?)
- GET /images?story_id=, GET /images/{id}
- POST /stories/{id}/elements, GET /stories/{id}/elements
- POST /conversations (story_id), POST /conversations/{id}/messages

## JSON Shapes (for textual inspection)

Story (response):
```json
{
  "id": "uuid",
  "user_id": "uuid",
  "title": "Violette and the Forest",
  "description": "A gentle bedtime adventure",
  "reading_level": "K-2",
  "mode": "basic",
  "created_at": "2025-09-01T12:00:00Z",
  "updated_at": "2025-09-01T12:00:00Z"
}
```

Page (response):
```json
{
  "id": "uuid",
  "story_id": "uuid",
  "page_number": 3,
  "text": "The brave little rabbit discovered...",
  "layout": {"image_position": "top", "text_blocks": 2}
}
```

Image (response):
```json
{
  "id": "uuid",
  "story_id": "uuid",
  "page_id": "uuid",
  "prompt": "whimsical forest, soft light, rabbit, watercolor",
  "style_hint": "watercolor, soft palette",
  "provider": "sd-webui",
  "provider_ref": "/buckets/stories/uuid/page-3.png",
  "metadata": {"steps": 30, "cfg": 5.5},
  "created_at": "2025-09-01T12:00:00Z"
}
```

StoryElement (response):
```json
{
  "id": "uuid",
  "story_id": "uuid",
  "type": "character",
  "name": "Violette the Dragon",
  "summary": "Purple-scaled dragon, kind and curious",
  "attributes": {"palette": ["#6A5ACD", "#FFD700"], "age": 7}
}
```

## Notes

- Keep all provider details in metadata/provider fields; avoid cross-vendor coupling.
- For MVP, store text as simple strings; upgrade to structured rich text later.
- Page-level link to Image is optional; images can be gallery-only until placed.



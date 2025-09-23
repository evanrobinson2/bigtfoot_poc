# Dreamsmith - MVP Architecture Specification

## 🎯 **MVP Scope**

Build a minimal viable product that demonstrates the core Dreamsmith concept: conversational storytelling that becomes illustrated books, with simple consistency via a Story Map and minimal, pluggable AI integrations.

## 🏗️ **Technology Stack**

### **Frontend**
- **React 18** + TypeScript
- **Chakra UI** for components and styling
- **React Query** for API state management
- **React Router** for navigation
- **Framer Motion** for animations

### **Backend**
- **FastAPI** + Python 3.10+
- **SQLAlchemy** for ORM
- **Supabase** for database and auth
- **Redis** for caching and sessions
- **Celery** for background tasks

### **AI Services**
- **LLM Provider (pluggable)** for natural language generation (vendor-agnostic)
- **Image Generation Provider (pluggable)** for illustrations (vendor-agnostic)
- **Backend-orchestrated tools (optional)** for future function selection

### **Infrastructure**
- Provider-neutral. For MVP, any managed Postgres and object storage will work. Hosting and CI/CD choices are intentionally deferred.

## 📁 **Project Structure**

```
src/
├── frontend/                 # React + Chakra UI
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/           # Page components
│   │   ├── hooks/           # Custom React hooks
│   │   ├── services/        # API service layer
│   │   ├── types/           # TypeScript type definitions
│   │   └── utils/           # Utility functions
│   ├── public/
│   └── package.json
├── backend/                  # FastAPI + Python
│   ├── app/
│   │   ├── api/             # API route handlers
│   │   ├── core/            # Core business logic
│   │   ├── models/          # SQLAlchemy models
│   │   ├── services/        # Service layer
│   │   └── utils/           # Utility functions
│   ├── requirements.txt
│   └── main.py
└── shared/                   # Shared types and utilities
    ├── types/               # TypeScript/Python shared types
    └── schemas/             # API schemas
```

## 🗄️ **Database Model (MVP)**

See `doc/db_requirements.md` for canonical MVP entities, relationships, and example JSON shapes. The model is provider-agnostic and focuses on: Users, Stories, Pages, Images, Conversations/Messages, StoryElements, and optional Collections.

## 🔌 **Minimal API Surface (MVP)**
```http
# Stories
POST   /api/stories
GET    /api/stories
GET    /api/stories/{id}
PATCH  /api/stories/{id}

# Pages
POST   /api/stories/{id}/pages
GET    /api/stories/{id}/pages
PATCH  /api/pages/{page_id}

# Images
POST   /api/stories/{id}/images          # body: prompt, style_hint, page_id?
GET    /api/images?story_id={id}
GET    /api/images/{id}

# Story Elements (Story Map)
POST   /api/stories/{id}/elements
GET    /api/stories/{id}/elements
PATCH  /api/elements/{element_id}

# Conversation
POST   /api/conversations                 # body: story_id
POST   /api/conversations/{id}/messages   # body: role, content
GET    /api/conversations/{id}/messages
```

## 🎨 **Frontend Components**

### **Core Components**
```typescript
// Chat Interface
<ChatInterface>
  <MessageList />
  <MessageInput />
  <TypingIndicator />
</ChatInterface>

// Book View
<BookView>
  <PageCanvas />
  <PageNavigator />
  <InlineEditor />
</BookView>

// Structure View
<StructureView>
  <StoryTree />
  <ElementInspector />
  <TimelinePanel />
</StructureView>

// Collections
<CollectionManager>
  <CollectionList />
  <CollectionEditor />
  <CollectionViewer />
</CollectionManager>
```

### **Page Structure**
```typescript
// Main App Layout
<AppLayout>
  <Header />
  <Sidebar />
  <MainContent>
    <ChatPage />
    <GalleryPage />
    <CollectionsPage />
    <SettingsPage />
  </MainContent>
</AppLayout>
```

## 🤖 **AI Integration Architecture**

### **Providers and Orchestration**
```python
class AiProviders:
    def __init__(self, llm_client, image_client):
        self.llm = llm_client      # any vendor
        self.image = image_client  # any vendor

class Orchestrator:
    def __init__(self, providers: AiProviders):
        self.providers = providers

    async def chat(self, story_context, message):
        return await self.providers.llm.generate(context=story_context, prompt=message)

    async def generate_image(self, prompt, style_hint=None, page_id=None):
        return await self.providers.image.generate(prompt=prompt, style_hint=style_hint)
```

## 🚀 **Development Phases**

### **Phase 1: Core Backend (Week 1-2)**
- [ ] API skeleton (stories, pages, images, elements, conversations)
- [ ] Pluggable provider interfaces (LLM, image)
- [ ] Persistence per `db_requirements.md`

### **Phase 2: Frontend Foundation (Week 3-4)**
- [ ] Book View and Structure View
- [ ] Chat interface (Basic + Advanced toggles)
- [ ] Minimal auth/session

### **Phase 3: AI Features (Week 5-6)**
- [ ] Story Map extraction helpers
- [ ] Image generation flows and placement
- [ ] Export pipeline (PDF/EPUB-lite)

### **Phase 4: Polish & Deploy (Week 7-8)**
- [ ] UX polish and accessibility
- [ ] Testing and QA artifacts (textual inspection JSON)
- [ ] Deployment plan (provider-neutral)

## 🔧 **Development Setup (MVP)**

- Frontend dev server and Backend API as separate processes; environment and hosting are implementation choices left open.
- Minimal environment variables: `DATABASE_URL`, `OBJECT_STORAGE_BUCKET`, `LLM_PROVIDER_URL` (optional), `IMAGE_PROVIDER_URL` (optional).

## 📊 **Success Criteria (MVP)**

### **Functional**
- [ ] Create a story in Basic mode via chat and generate at least 3 placed images
- [ ] Edit story in Advanced mode with visible Story Map elements
- [ ] Export a multi-page PDF with text and images

### **Operational**
- [ ] Pluggable providers with no vendor lock-in in code
- [ ] Persist textual inspection artifacts for generations (prompts, params, refs)

This architecture focuses on Dreamsmith’s MVP with internal consistency, provider-agnostic integrations, and a narrow, testable surface. 🚀

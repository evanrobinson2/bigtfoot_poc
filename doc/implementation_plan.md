# Dreamsmith MVP Implementation Plan
## ADHD-Friendly Development with Quick Wins

### Philosophy
Each stage delivers a **working, testable system** that can be demonstrated and validated. No stage takes longer than 2-3 days, and each builds on the previous with immediate visual/functional feedback.

---

## Stage 1: Foundation & Scaffolding (2-3 days)
**Goal**: Get the basic infrastructure running and testable

### Backend Foundation
- [ ] **FastAPI project setup** with basic structure
- [ ] **Database schema implementation** (PostgreSQL/SQLite for dev)
- [ ] **SQLAlchemy models** for all core entities from `db_requirements.md`
- [ ] **Basic CRUD endpoints** for Stories, Pages, Images, StoryElements
- [ ] **Database migration system** (Alembic)
- [ ] **Health check endpoint** (`GET /health`)

### Frontend Scaffolding
- [ ] **React + TypeScript setup** with Vite
- [ ] **Basic routing** (Home, Stories, Story Editor)
- [ ] **UI component library** (Chakra UI or similar)
- [ ] **API client setup** (Axios/React Query)
- [ ] **Basic layout** (header, sidebar, main content area)

### Validation Criteria
- [ ] Backend runs on `localhost:8000` with health check responding
- [ ] Frontend runs on `localhost:3000` with navigation working
- [ ] Database schema created and can be inspected
- [ ] API endpoints return JSON (even if empty data)
- [ ] Frontend can make API calls (even if they fail gracefully)

**Dopamine Hit**: "I can see the app running and navigate around!"

---

## Stage 2: Data Flow & Basic UI (2-3 days)
**Goal**: Connect frontend to backend with real data

### Backend Enhancements
- [ ] **Complete CRUD operations** for all entities
- [ ] **Input validation** with Pydantic models
- [ ] **Error handling** with proper HTTP status codes
- [ ] **CORS setup** for frontend communication
- [ ] **Basic logging** and request tracking

### Frontend Data Integration
- [ ] **API service layer** with proper error handling
- [ ] **State management** (React Query for server state)
- [ ] **Loading states** and error boundaries
- [ ] **Basic forms** for creating/editing stories
- [ ] **Data display components** (story list, story details)

### Validation Criteria
- [ ] Can create a new story via frontend form
- [ ] Can view list of stories
- [ ] Can edit story details
- [ ] Can delete stories
- [ ] All CRUD operations work end-to-end
- [ ] Error states are handled gracefully

**Dopamine Hit**: "I can create and manage stories through the UI!"

---

## Stage 3: Story Creation Interface (2-3 days)
**Goal**: Basic story writing and page management

### Backend Story Logic
- [ ] **Story creation workflow** (initialize with first page)
- [ ] **Page management** (add, reorder, delete pages)
- [ ] **Text content handling** (store and retrieve page text)
- [ ] **Story metadata** (title, description, reading level)
- [ ] **Basic validation** (required fields, content limits)

### Frontend Story Editor
- [ ] **Story creation wizard** (title, description, mode selection)
- [ ] **Page editor interface** (text input, page navigation)
- [ ] **Basic/Advanced mode toggle** (UI changes, not functionality yet)
- [ ] **Page management** (add, delete, reorder pages)
- [ ] **Auto-save functionality** (draft saving)

### Validation Criteria
- [ ] Can create a story with title and description
- [ ] Can add multiple pages to a story
- [ ] Can edit text content on each page
- [ ] Can navigate between pages
- [ ] Can save and reload story with all content intact
- [ ] Mode toggle changes UI (even if functionality is the same)

**Dopamine Hit**: "I can write a multi-page story and it saves properly!"

---

## Stage 4: AI Integration (3-4 days)
**Goal**: Connect to AI providers for text generation

### Backend AI Services
- [ ] **Provider abstraction layer** (LLM client interface)
- [ ] **Basic LLM integration** (OpenAI, Anthropic, or local model)
- [ ] **Prompt engineering** for story generation
- [ ] **Context management** (story context, character info)
- [ ] **Response handling** and content extraction

### Frontend AI Features
- [ ] **Chat interface** for story creation
- [ ] **AI suggestions** for story content
- [ ] **Character/setting prompts** (basic Story Map integration)
- [ ] **Text generation** (continue story, rewrite sections)
- [ ] **Loading states** for AI operations

### Validation Criteria
- [ ] Can start a story with AI assistance
- [ ] Can generate story content based on prompts
- [ ] Can continue existing stories with AI
- [ ] AI responses are relevant and coherent
- [ ] Can save AI-generated content to pages
- [ ] Basic error handling for AI failures

**Dopamine Hit**: "The AI is helping me write stories!"

---

## Stage 5: Image Generation (3-4 days)
**Goal**: Add illustration generation to stories

### Backend Image Services
- [ ] **Image provider abstraction** (Stable Diffusion, DALL-E, etc.)
- [ ] **Image generation endpoints** (prompt to image)
- [ ] **Image storage** (local filesystem or cloud storage)
- [ ] **Image metadata** (prompts, generation params, file paths)
- [ ] **Image management** (associate with pages, delete unused)

### Frontend Image Features
- [ ] **Image generation interface** (prompt input, generate button)
- [ ] **Image placement** on pages (drag and drop or simple selection)
- [ ] **Image gallery** (view all generated images)
- [ ] **Image editing** (regenerate, replace, delete)
- [ ] **Basic image optimization** (resize, compress)

### Validation Criteria
- [ ] Can generate images from text prompts
- [ ] Can place images on story pages
- [ ] Can view all generated images
- [ ] Can regenerate images with different prompts
- [ ] Images are properly stored and linked to stories
- [ ] Basic image optimization works

**Dopamine Hit**: "I can create illustrated stories with AI!"

---

## Stage 6: Story Map Integration (2-3 days)
**Goal**: Basic consistency tracking and Story Map features

### Backend Story Map
- [ ] **StoryElement management** (characters, settings, themes)
- [ ] **Element relationships** (basic linking between elements)
- [ ] **Consistency checking** (basic validation rules)
- [ ] **Element extraction** (from story text)
- [ ] **Element updates** (propagate changes to story content)

### Frontend Story Map
- [ ] **Story Map panel** (character cards, setting cards)
- [ ] **Element creation** (add characters, settings, themes)
- [ ] **Element editing** (modify existing elements)
- [ ] **Element linking** (associate elements with story content)
- [ ] **Consistency indicators** (show when elements are used)

### Validation Criteria
- [ ] Can create and edit Story Map elements
- [ ] Can link elements to story content
- [ ] Can view all elements in a story
- [ ] Basic consistency checking works
- [ ] Element changes affect story content
- [ ] Story Map panel is accessible in Advanced mode

**Dopamine Hit**: "The Story Map is tracking my story elements!"

---

## Stage 7: Export & Polish (2-3 days)
**Goal**: Complete the MVP with export functionality

### Backend Export
- [ ] **PDF generation** (text + images in book format)
- [ ] **Export metadata** (title, author, date, page numbers)
- [ ] **Image optimization** for print
- [ ] **Layout engine** (basic page formatting)
- [ ] **Export queue** (handle large stories)

### Frontend Export
- [ ] **Export interface** (export button, format selection)
- [ ] **Export preview** (show how the book will look)
- [ ] **Export progress** (loading states, progress bars)
- [ ] **Download functionality** (save PDF to device)
- [ ] **Export history** (view previous exports)

### Validation Criteria
- [ ] Can export a story to PDF
- [ ] PDF contains all text and images
- [ ] PDF is properly formatted and readable
- [ ] Can download PDF to local device
- [ ] Export works for stories of different lengths
- [ ] Export progress is visible to user

**Dopamine Hit**: "I can export my story as a beautiful PDF book!"

---

## Stage 8: Advanced Features & Polish (3-4 days)
**Goal**: Add Advanced mode features and polish the experience

### Advanced Mode Features
- [ ] **Timeline view** (chronological story structure)
- [ ] **Character development** (arcs, relationships)
- [ ] **Setting management** (locations, environmental details)
- [ ] **Theme tracking** (moral, mood, style consistency)
- [ ] **Advanced editing** (bulk operations, find/replace)

### UI/UX Polish
- [ ] **Responsive design** (mobile, tablet, desktop)
- [ ] **Accessibility** (keyboard navigation, screen readers)
- [ ] **Performance optimization** (lazy loading, caching)
- [ ] **Error handling** (comprehensive error states)
- [ ] **User feedback** (toasts, confirmations, help text)

### Validation Criteria
- [ ] Advanced mode has distinct functionality
- [ ] All features work on different screen sizes
- [ ] App is accessible to users with disabilities
- [ ] Performance is smooth and responsive
- [ ] Error states are helpful and recoverable
- [ ] User experience is polished and professional

**Dopamine Hit**: "This feels like a real, professional app!"

---

## Success Metrics by Stage

### Stage 1-2: Foundation
- [ ] App runs locally without errors
- [ ] Basic CRUD operations work
- [ ] Frontend and backend communicate

### Stage 3-4: Core Functionality
- [ ] Can create and edit stories
- [ ] AI integration works
- [ ] Content is saved and retrievable

### Stage 5-6: Rich Features
- [ ] Images are generated and placed
- [ ] Story Map tracks elements
- [ ] Consistency is maintained

### Stage 7-8: Complete MVP
- [ ] Can export to PDF
- [ ] Advanced mode works
- [ ] App is polished and usable

## Development Tips

### **Daily Validation**
- End each day with a working, testable feature
- Commit working code frequently
- Test each feature thoroughly before moving on

### **Quick Wins Strategy**
- Start with the simplest possible implementation
- Add complexity only when basic functionality works
- Focus on user-visible features first

### **ADHD-Friendly Practices**
- Use timers (25-minute Pomodoros)
- Take breaks between stages
- Celebrate each completed stage
- Keep a visible progress tracker

This plan ensures you get regular dopamine hits while building a solid, testable MVP that can grow into the full Dreamsmith vision!


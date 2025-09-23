# Dreamsmith - Technical Design Document (MVP)

## The Big Idea: Interactive Storytelling with Artifact Creation

Dreamsmith transforms storytelling from passive consumption into active creation. Families collaborate with AI to build narratives that automatically become tangible artifacts—beautifully illustrated digital books, professional PDFs, and physical publications. The platform bridges the gap between imagination and creation, allowing anyone to become both storyteller and publisher.

**Core Innovation:** Real-time collaborative storytelling that seamlessly transforms conversations into professionally formatted, illustrated books with visual consistency and narrative coherence maintained throughout the entire process.

## Dual-Mode Experience Architecture

### 🌱 Basic Mode: Family Storytelling
**Target:** Parents with children (ages 4-12) creating bedtime stories and family memories

**Experience Characteristics:**
- AI manages all complexity invisibly
- Story Bible operates behind the scenes
- Streamlined interface with minimal choices
- Optimized for 15-20 minute story sessions
- One-click book creation
- Limited but essential editing capabilities

**User Journey:** 
Conversation → Story → Illustrations → Book → Export

### 🚀 Advanced Mode
**Target:** Educators, hobbyist writers, families creating complex narratives

**Experience Characteristics:**
- Full Story Map panel access
- Complete visual aesthetic control
- Timeline manipulation and beat restructuring  
- Advanced editing and consistency management
- Multi-format export capabilities
- Professional publishing features

**User Journey:**
Planning → Collaborative Creation → Advanced Editing → Multi-format Publishing

## User Interface Design

### Core Interface Architecture

The application uses a **contextual workspace model** where the interface adapts based on the selected mode and current task. The layout consists of:

1. **Persistent Top Navigation**
2. **Contextual Left Sidebar** (collapsible)
3. **Primary Work Area** (mode-dependent)
4. **Contextual Right Panel** (AI Chat or Story Map)
5. **Bottom Context Bar** (tool-specific controls)

### Mode Switching Paradigm

Users can seamlessly transition between modes without losing work:
- **Basic → Advanced:** "Unlock advanced features" with guided onboarding
- **Advanced → Basic:** "Simplify interface" with feature hiding
- **Cross-mode compatibility:** All stories work in both modes

## Story-Writing Mode (Conversation Interface)

### Basic Mode Interface

**Layout:**
- **Full-screen chat interface** resembling ChatGPT/Claude
- **Story preview panel** (collapsible right sidebar)
- **Minimal controls** in header (save, export to book)
- **AI narrator** manages all Story Map elements invisibly

**Core Features:**
- **Natural conversation flow** with AI narrator
- **Real-time story text generation** visible in preview panel
- **Automatic illustration creation** (3-5 second generation)
- **Smart story structure guidance** (AI ensures beginning/middle/end)
- **Seamless mode switching** to Book View when complete

**AI Behavior in Basic Mode:**
- Asks engaging questions to develop plot and characters
- Maintains visual consistency automatically
- Generates images at optimal story beats
- Guides toward natural story conclusions
- Handles all continuity management invisibly

### Advanced Mode Interface

**Layout:**
- **Split-screen design** with chat interface and Story Map
- **Live Story Map panel** showing all narrative elements
- **Advanced controls** in left sidebar (style selection, timeline tools)
- **Real-time element tracking** with visual indicators

**Enhanced Features:**
- **Visible Story Map integration** with live updates
- **Visual aesthetic controls** (art style, palette, mood selection)
- **Timeline manipulation** during conversation
- **Character/setting pre-definition** before story creation
- **Advanced export options** and format selection

**AI Behavior in Advanced Mode:**
- References Story Map elements explicitly ("Should Violette keep her purple scales?")
- Asks for aesthetic preferences and style guidance
- Provides structural suggestions and alternative narrative paths
- Offers technical writing assistance (pacing, character development)

## Book View Mode (Visual Editor)

### Core Visual Design

**Book Metaphor Implementation:**
- **Realistic book rendering** with subtle shadows and depth
- **Page-turning animations** with physics-based transitions  
- **Adaptive page layouts** that adjust to content length
- **Professional typography** with multiple font options
- **Margin and spacing controls** for print optimization

### Interactive Editing System

**Element Selection Framework:**
- **Click-to-select** any text block, image, or layout element
- **Visual highlighting** with selection boundaries
- **Context-sensitive tool panels** appear based on selection type
- **Drag-and-drop repositioning** within layout constraints
- **Multi-element selection** for batch operations

**Text Editing Capabilities:**
- **Inline text editing** with immediate preview
- **AI-powered text suggestions** ("Make this more exciting")
- **Reading level adjustment** with complexity indicators
- **Font and formatting controls** optimized for children's books
- **Automatic text reflow** maintaining page balance

**Image Management System:**
- **AI image replacement** with style consistency maintained
- **Image positioning controls** (full-page, inline, wrapped)
- **Batch image re-styling** for entire story transformation
- **Custom image upload** with AI integration suggestions
- **Aspect ratio and cropping tools** for layout optimization

### Layout and Design Tools

**Page Layout Engine:**
- **Template library** with professional children's book layouts
- **Adaptive grid system** that maintains readability
- **Automatic text-image balance** ensuring visual appeal
- **Page break optimization** for narrative flow
- **Margin and safety area controls** for print requirements

**Visual Consistency Management:**
- **Style lock system** preventing accidental inconsistencies
- **Color palette enforcement** across all story elements
- **Character appearance tracking** with model sheet references
- **Setting consistency verification** across scenes

## Structure View Mode (Technical Editor)

### Data Model Visualization

**Note:** This "Storybook Structure" represents the finished narrative product (pages, layout, flow), while the "Story Map" (see separate doc) is the backend blueprint—the author's corkboard that tracks characters, settings, and consistency rules. The Storybook references Story Map elements but focuses on presentation and sequence.

**Hierarchical Storybook Structure:**
```
Story
├── Metadata (title, author, creation date, style settings)
├── Characters []
│   ├── Identity (name, species, age, appearance)
│   ├── Personality (traits, voice, mannerisms)
│   ├── Relationships (connections to other characters)
│   └── Visual Assets (character sheets, poses, expressions)
├── Settings []
│   ├── Locations (geography, time, atmosphere)
│   ├── Environmental Rules (physics, magic, constraints)
│   └── Visual References (environment sheets, lighting)
├── Timeline []
│   ├── Story Beats (chronological sequence)
│   ├── Causal Relationships (cause → effect mapping)
│   └── Subplot Tracking (secondary narrative threads)
├── Artifacts []
│   ├── Objects (magical items, tools, symbols)
│   ├── Properties (powers, limitations, significance)
│   └── Visual Design (prop sheets, consistency references)
└── Narrative Pages []
    ├── Text Content (story text with markup)
    ├── Image References (illustration specifications)
    └── Layout Data (positioning, formatting, styles)
```

### Advanced Editing Interface

**Component Tree Panel:**
- **Expandable/collapsible hierarchy** showing all story elements
- **Drag-and-drop reorganization** with automatic conflict detection
- **Search and filter capabilities** for large stories
- **Batch editing tools** for consistent changes across elements

**Image Gallery Management:**
- **Grid view of all story illustrations** with metadata
- **Batch re-styling tools** for complete visual transformation
- **Image versioning system** with rollback capabilities
- **Custom upload integration** with AI enhancement suggestions
- **Export controls** for individual images or complete sets

**Template and Variable System:**
- **Markup-based text editing** with variable insertion
- **Template inheritance** for consistent formatting
- **Custom template creation** for recurring story elements
- **Variable binding** linking text to Story Map elements

## Story Map (Consistency Management System)

### Core Architecture

The Story Map serves as the "source of truth" for all narrative elements, ensuring consistency across text, images, and user interactions. It operates as both a reference system and an active consistency engine.

### Story Map Interface Design

**Tabbed Organization System:**
- **Characters Tab:** Visual character cards with edit capabilities
- **Settings Tab:** Location cards with environmental details  
- **Timeline Tab:** Interactive chronological story structure
- **Artifacts Tab:** Object library with visual references
- **Themes Tab:** Tone and message consistency tracking
- **Aesthetics Tab:** Visual style guide and constraints

**Character Management:**
- **Character cards** with portrait, key traits, and relationship mapping
- **Character arc visualization** showing development over time
- **Voice consistency tracking** with dialogue pattern recognition
- **Model sheet integration** for visual appearance standards
- **Relationship web** showing character connections and dynamics

**Setting and World Management:**
- **Location cards** with environmental descriptions and rules
- **Continuity tracking** for time-of-day, weather, and season consistency
- **World rules definition** (magic systems, physics, social structures)
- **Environmental mood tracking** for atmospheric consistency
- **Reference image library** for location consistency

**Timeline and Plot Management:**
- **Interactive timeline** with draggable story beats
- **Cause-and-effect relationship mapping** between events
- **Subplot tracking** with resolution verification
- **Pacing analysis** showing story rhythm and tension curves
- **Alternative path exploration** for story branching possibilities

### Consistency Engine

**Auto-Detection System:**
- **New element recognition** during story creation
- **Contradiction detection** across all story components  
- **Consistency scoring** for overall narrative coherence
- **Automatic categorization** of story elements into appropriate tabs

**Propagation Management:**
- **Change impact analysis** showing affected story elements
- **Batch update system** for consistent changes across content
- **Version control** with rollback capabilities for major changes
- **Conflict resolution interface** for contradictory edits

**AI Integration:**
- **Smart suggestions** for resolving inconsistencies
- **Automatic text updates** when Story Map elements change
- **Image prompt regeneration** maintaining visual consistency
- **Narrative flow analysis** ensuring story structure integrity

## Backend Capabilities (MVP)

### Real-Time Collaboration (deferred)

**Multi-User Support:**
- **WebSocket connections** for real-time story development
- **Conflict resolution algorithms** for simultaneous editing
- **User presence indicators** showing who's actively participating
- **Permission management** for parent/child collaboration controls

**State Synchronization:**
- **Operational transformation** for collaborative text editing
- **Real-time Story Map updates** across all connected clients
- **Version reconciliation** for offline/online synchronization
- **Change broadcasting** with selective update propagation

### AI Integration Layer (provider-agnostic)

**Language Model Management:**
- **Context-aware prompt generation** using Story Map data
- **Response streaming** for real-time conversation experience
- **Multi-turn conversation handling** with memory management
- **Content filtering** ensuring age-appropriate responses

**Image Generation Pipeline:**
- **Style-consistent prompt engineering** using visual templates
- **Batch image generation** for story transformation workflows
- **Image caching and optimization** for quick retrieval
- **Style transfer capabilities** for artistic transformation

**Consistency Validation:**
- **Automated contradiction detection** across story elements
- **Suggestion generation** for resolving inconsistencies
- **Quality scoring** for generated content appropriateness
- **Continuous learning** from user feedback and corrections

### Content Management System (MVP)

**Story Data Architecture:**
- **Hierarchical document storage** supporting nested story elements
- **Version control system** with branching and merging capabilities
- **Metadata indexing** for search and discovery features
- **Binary asset management** for images and media files

**Template and Style Management:**
- **Template library system** with categorization and search
- **Style definition storage** with inheritance capabilities
- **Custom template creation** tools with validation
- **Asset bundling** for consistent template distribution

**Export and Publishing Pipeline:**
- **Multi-format generation** (PDF, EPUB, print-ready files)
- **Quality assurance automation** for export validation
- **Print service integration** with API connectivity
- **Batch processing** for large-scale export operations

### Performance and Scalability (out of scope for MVP)

**Caching Strategy:**
- **Multi-level caching** for frequently accessed content
- **Intelligent prefetching** based on user behavior patterns
- **CDN integration** for global image and asset delivery
- **Database query optimization** for large story collections

**Resource Management:**
- **AI token optimization** to manage API costs efficiently
- **Image generation queuing** with priority-based processing
- **Background processing** for non-critical operations
- **Resource pooling** for scalable concurrent user support

## Integration Points and Data Flow

### Story Creation Workflow

1. **Initiation:** User starts conversation in Story-Writing Mode
2. **AI Processing:** Natural language understanding with context building
3. **Story Map Population:** Automatic element extraction and categorization
4. **Content Generation:** Text and image creation with consistency checking
5. **Real-Time Updates:** Live synchronization across all interface panels
6. **Validation:** Continuous consistency checking and conflict resolution
7. **Book Assembly:** Automated layout generation based on story structure
8. **Export Preparation:** Multi-format content preparation with quality assurance

### Cross-Mode Data Consistency

**Shared Data Model:**
All modes operate on the same underlying story representation, ensuring seamless transitions and consistent user experience regardless of interface complexity.

**Mode-Specific Optimizations:**
Each mode presents and manipulates data optimally for its use case while maintaining compatibility with other modes through the central data model.

**User Experience Continuity:**
Users can switch between modes at any point without losing work or context, with appropriate onboarding and feature discovery to support the transition.

## Conclusion

Dreamsmith's technical design centers on creating a seamless bridge between imagination and professional-quality artifact creation. By combining conversational AI, lightweight consistency management, and adaptive user interfaces, the MVP enables anyone to create beautiful, coherent stories regardless of technical expertise.

The dual-mode approach ensures accessibility for families while providing depth for educational and hobbyist use cases. The Story Map system serves as the foundation for maintaining narrative and visual consistency, while the flexible interface architecture allows users to work in their preferred mode of interaction.

This MVP foundation supports the core vision: transforming collaborative storytelling into a magical experience that produces treasured, professional-quality artifacts that families can keep forever.
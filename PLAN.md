# EchoLearn -- Project Plan

> A voice-powered AI tutor that knows your family, adapts to every age, explains the world, tells stories, and quizzes kids -- all through natural conversation.

---

## 1. Vision & Target Users

### Vision

Every family deserves a patient, always-available tutor that speaks at the right level. EchoLearn is an AI voice companion that:

- **Explains anything** ("Why does rain happen?") at the listener's age level
- **Tells personalized stories** using the child's name, interests, and family context
- **Quizzes and reinforces** learning with age-appropriate questions
- **Grows with the family** -- tracks each member's progress and adapts over time

### Target Users

| Persona | Description |
|---------|-------------|
| **Parent (Admin)** | Sets up family, manages profiles, reviews learning progress, controls content |
| **Young Child (3-6)** | Voice-first interaction, simple tap UI, picture-heavy, short sessions |
| **Older Child (7-12)** | Can read/type, longer sessions, curiosity-driven exploration |
| **Teen (13-17)** | Study companion, exam prep, deeper explanations |
| **Adult Learner** | Full-depth answers, self-directed, can also learn alongside kids |

### Core Features (MVP)

1. **Family Profiles** -- multi-member household with per-person age/preferences
2. **Ask Anything** -- voice or text question -> age-adapted explanation
3. **Story Time** -- AI-generated stories that teach concepts, personalized to the child
4. **Quiz Me** -- age-appropriate quizzes generated from recent learning
5. **Voice Interaction** -- full STT/TTS pipeline for hands-free use
6. **Parent Dashboard** -- review what kids learned, set topics, view progress

---

## 2. System Architecture

```
+------------------------------------------------------+
|                    CLIENT LAYER                       |
|  +------------------+  +---------------------------+ |
|  | Mobile App       |  | Web Dashboard (Parents)   | |
|  | (React Native /  |  | (Next.js)                 | |
|  |  Expo)           |  |                           | |
|  +--------+---------+  +-------------+-------------+ |
|           |                          |                |
+-----------+--------------------------+----------------+
            |          HTTPS / WSS     |
+-----------+--------------------------+----------------+
|                    API GATEWAY                        |
|              (FastAPI + WebSocket)                    |
+-----------+--------------------------+----------------+
            |                          |
   +--------v--------+     +----------v-----------+
   |  REST API        |     |  Voice Stream API    |
   |  /ask            |     |  WebSocket endpoint  |
   |  /story          |     |  audio in -> text    |
   |  /quiz           |     |  text -> audio out   |
   |  /family         |     |                      |
   |  /progress       |     |                      |
   +--------+---------+     +----------+-----------+
            |                          |
   +--------v--------------------------v-----------+
   |              ORCHESTRATION LAYER               |
   |                                                |
   |  +------------------+  +--------------------+ |
   |  | Age-Adaptive     |  | Voice Pipeline     | |
   |  | Engine           |  | Manager            | |
   |  | - prompt builder |  | - STT (Whisper)    | |
   |  | - level selector |  | - TTS (ElevenLabs) | |
   |  | - context inject |  | - stream stitcher  | |
   |  +--------+---------+  +---------+----------+ |
   |           |                       |            |
   |  +--------v---------+            |            |
   |  | Content Modules  |            |            |
   |  | - Explainer      |            |            |
   |  | - Storyteller    |            |            |
   |  | - Quiz Generator |            |            |
   |  +--------+---------+            |            |
   |           |                       |            |
   +-----------|----------+------------|------------+
               |          |            |
      +--------v---+  +---v--------+  |
      | LLM API    |  | Vector DB  |  |
      | (GPT-4o /  |  | (pgvector) |  |
      | Claude)    |  | family ctx |  |
      +------------+  +------------+  |
                                      |
   +----------------------------------v-----------+
   |              DATA LAYER                       |
   |                                               |
   |  +---------------+  +-----------+ +---------+ |
   |  | PostgreSQL    |  | Redis     | | S3/Blob | |
   |  | - families    |  | - cache   | | - audio | |
   |  | - profiles    |  | - sessions| | - media | |
   |  | - sessions    |  | - rate lim| |         | |
   |  | - quiz results|  +-----------+ +---------+ |
   |  | - stories     |                            |
   |  +---------------+                            |
   +-----------------------------------------------+
```

### Key Architecture Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Backend framework | **Python / FastAPI** | Native async, best AI/ML ecosystem, easy WebSocket support |
| Mobile framework | **React Native (Expo)** | Cross-platform, large ecosystem, Expo for fast iteration |
| Web dashboard | **Next.js** | SSR for parent dashboard, shared component library with mobile web |
| Primary DB | **PostgreSQL + pgvector** | Relational for families/profiles, vector extension for semantic context |
| Cache | **Redis** | Session state, response caching, rate limiting |
| LLM | **OpenAI GPT-4o** (primary), **Claude** (fallback) | Best quality for educational content, multi-model fallback |
| STT | **OpenAI Whisper API** | Best accuracy for child speech, streaming support |
| TTS | **ElevenLabs** (primary), **OpenAI TTS** (fallback) | Most natural voices, character voices for storytelling |
| Object storage | **S3-compatible** | Audio recordings, generated story illustrations |
| Deployment | **Docker Compose** (dev), **AWS ECS/Fly.io** (prod) | Simple local dev, scalable prod |

---

## 3. Data Models

### 3.1 Family & Profiles

```
Family
├── id: UUID (PK)
├── name: string                    -- "The Smith Family"
├── created_at: timestamp
├── subscription_tier: enum         -- free | plus | premium
├── settings: JSONB                 -- content filters, language, etc.
│
├── members: [FamilyMember]
│   ├── id: UUID (PK)
│   ├── family_id: UUID (FK)
│   ├── name: string                -- "Emma"
│   ├── role: enum                  -- parent | child
│   ├── date_of_birth: date         -- used to compute age dynamically
│   ├── avatar_url: string?
│   ├── voice_preference: string?   -- preferred TTS voice ID
│   ├── interests: string[]         -- ["dinosaurs", "space", "cooking"]
│   ├── reading_level: enum?        -- auto-detected or parent-set override
│   ├── pin_hash: string?           -- simple PIN for child profile switching
│   └── is_active: bool
│
├── pets: [FamilyPet]              -- used for story personalization
│   ├── name: string
│   └── type: string                -- "dog", "cat", "hamster"
│
└── context_facts: [FamilyContext]  -- RAG-searchable family knowledge
    ├── id: UUID (PK)
    ├── family_id: UUID (FK)
    ├── fact: text                   -- "We live in Seattle", "Dad is a firefighter"
    ├── embedding: vector(1536)      -- for semantic search
    └── added_by: UUID (FK)
```

### 3.2 Age Levels & Adaptation Profiles

```
AgeLevelProfile (configuration, not per-user)
├── level_key: string (PK)          -- "toddler" | "early_child" | "child" | "preteen" | "teen" | "adult"
├── age_range: int4range            -- [3,6) | [6,8) | [8,11) | [11,14) | [14,18) | [18,∞)
├── vocabulary_grade: int           -- Flesch-Kincaid target grade level
├── max_sentence_length: int        -- words per sentence target
├── explanation_length: enum        -- very_short | short | medium | long | detailed
├── analogy_style: string           -- "everyday objects" | "school subjects" | "real-world systems"
├── humor_level: enum               -- silly | light | moderate | dry
├── question_format: enum           -- binary_choice | multiple_choice | short_answer | open_ended
└── prompt_template: text           -- base system prompt for this level
```

**Default Level Configurations:**

| Level | Age | Vocab Grade | Sentence Len | Explanation | Analogy Style | Quiz Format |
|-------|-----|-------------|-------------|-------------|---------------|-------------|
| `toddler` | 3-5 | K-1 | 8 words | very_short (2-3 sentences) | everyday objects, family | binary choice ("Is it A or B?") |
| `early_child` | 6-7 | 1-2 | 12 words | short (3-5 sentences) | home + school | 2-3 choices |
| `child` | 8-10 | 3-4 | 15 words | medium (1 paragraph) | school subjects, nature | 4 choices |
| `preteen` | 11-13 | 5-6 | 20 words | medium-long (2 paragraphs) | real-world systems | 4 choices + short answer |
| `teen` | 14-17 | 8-10 | no limit | long (3+ paragraphs) | scientific/technical | short answer + open ended |
| `adult` | 18+ | no limit | no limit | detailed | domain-specific | open ended |

### 3.3 Sessions & Learning

```
Session
├── id: UUID (PK)
├── member_id: UUID (FK)
├── started_at: timestamp
├── ended_at: timestamp?
├── mode: enum                      -- ask | story | quiz | freeform
└── device_info: JSONB

Interaction
├── id: UUID (PK)
├── session_id: UUID (FK)
├── member_id: UUID (FK)
├── timestamp: timestamp
├── input_type: enum                -- voice | text
├── input_text: text                -- transcribed or typed
├── input_audio_url: string?        -- S3 path to original audio
├── response_text: text
├── response_audio_url: string?
├── age_level_used: string          -- which level was applied
├── topic_tags: string[]            -- auto-extracted: ["weather", "water cycle"]
├── llm_model: string               -- "gpt-4o", "claude-3.5-sonnet"
├── latency_ms: int                 -- end-to-end response time
└── feedback: enum?                 -- thumbs_up | thumbs_down | null

QuizAttempt
├── id: UUID (PK)
├── session_id: UUID (FK)
├── member_id: UUID (FK)
├── topic: string
├── question_text: text
├── question_type: enum             -- binary | multiple_choice | short_answer | open_ended
├── options: JSONB?                 -- for multiple choice
├── correct_answer: text
├── user_answer: text
├── is_correct: bool
├── difficulty_level: string
├── answered_at: timestamp
└── time_taken_ms: int

StorySession
├── id: UUID (PK)
├── session_id: UUID (FK)
├── member_id: UUID (FK)
├── title: string
├── topic: string                   -- concept being taught
├── full_text: text
├── personalization_context: JSONB  -- {"child_name": "Emma", "pet": "Buddy"}
├── age_level: string
├── duration_seconds: int
├── completed: bool
└── rating: int?                    -- 1-5 stars from child
```

### 3.4 Content & Knowledge

```
TopicKnowledgeBase
├── id: UUID (PK)
├── topic: string                   -- "water cycle"
├── category: string                -- "science/earth"
├── facts: JSONB                    -- structured facts for grounding
├── embedding: vector(1536)
└── difficulty_spectrum: JSONB      -- key facts per age level

CuratedStoryTemplate
├── id: UUID (PK)
├── title: string
├── topic: string
├── age_level: string
├── template_text: text             -- with {{child_name}}, {{pet_name}} placeholders
├── moral: string?
└── category: string                -- "science" | "history" | "moral" | "bedtime"
```

---

## 4. Age-Adaptive Explanation Engine

This is the core differentiator of EchoLearn. The engine transforms any question into an age-appropriate, family-contextualized answer.

### 4.1 Pipeline

```
Question In ──> [1. Member Lookup] ──> [2. Level Resolution] ──> [3. Context Retrieval]
                                                                         │
    ┌────────────────────────────────────────────────────────────────────┘
    v
[4. Prompt Assembly] ──> [5. LLM Generation] ──> [6. Safety Filter] ──> [7. Response Out]
                                                                              │
                                                         [8. Follow-up Offer] ┘
                                                         "Want a quiz?" / "Want a story?"
```

**Step Details:**

1. **Member Lookup** -- Identify who is asking (voice ID or profile selection)
2. **Level Resolution** -- Compute age from DOB, map to `AgeLevelProfile`, allow override ("explain it simpler")
3. **Context Retrieval** -- Semantic search `FamilyContext` + recent `Interaction` history via pgvector
4. **Prompt Assembly** -- Build the full prompt (see below)
5. **LLM Generation** -- Stream to LLM with structured output constraints
6. **Safety Filter** -- Content filtering for age-appropriateness (no violence, profanity, etc.)
7. **Response Out** -- Text + TTS audio streamed back
8. **Follow-up Offer** -- Suggest next action based on topic

### 4.2 Prompt Architecture

```python
SYSTEM_PROMPT = """
You are EchoLearn, a warm and curious tutor talking to {member.name}, 
who is {member.age} years old.

## Your Rules
- Use vocabulary at a grade {level.vocabulary_grade} level
- Keep sentences under {level.max_sentence_length} words
- Give {level.explanation_length} explanations
- Use {level.analogy_style} analogies
- Humor level: {level.humor_level}
- NEVER use scary, violent, or inappropriate content
- If you don't know something, say so honestly

## About {member.name}'s Family
{family_context_facts}

## {member.name}'s Interests
{member.interests}

## Recent Conversation
{recent_interactions_summary}
"""

USER_PROMPT = "{transcribed_question}"
```

### 4.3 Example: "Why does rain happen?"

**5-year-old (Emma):**
> You know how when you breathe on a cold window, it gets all foggy? That's tiny water drops! Rain is like that but in the sky. The sun heats up water in puddles and oceans, and it floats up into the sky like invisible steam. When it gets really high where it's cold, all those tiny drops hug together into clouds. When the cloud gets too heavy with drops, they fall down as rain! It's like the sky is sharing its water with us. Want me to tell you a story about a raindrop named Splash?

**10-year-old (Jake):**
> Rain is part of something called the **water cycle**. Here's how it works: The sun's heat causes water from oceans, lakes, and rivers to evaporate -- that means it turns from liquid into water vapor (an invisible gas). This vapor rises into the atmosphere where it's cooler. When it cools down enough, it **condenses** around tiny dust particles to form water droplets -- that's what clouds are made of. When millions of these droplets combine and get heavy enough, gravity pulls them down as rain. This is called **precipitation**. Fun fact: a single raindrop falls at about 14 mph! Want to take a quick quiz on the water cycle?

**Adult:**
> Precipitation occurs through the hydrological cycle. Solar radiation drives evaporation from surface water bodies, producing water vapor that rises via convective currents. As air parcels ascend and undergo adiabatic cooling, they reach the dew point temperature where supersaturation occurs. Water vapor then nucleates around cloud condensation nuclei (CCN) -- typically aerosol particles 0.1-1 μm in diameter -- forming cloud droplets (~10 μm). Rain requires droplet growth beyond ~100 μm, achieved through collision-coalescence (warm rain process) or the Bergeron-Findeisen process in mixed-phase clouds where ice crystals grow at the expense of supercooled water droplets due to differences in saturation vapor pressure. Terminal velocity of raindrops ranges from 2-9 m/s depending on diameter (0.5-5 mm).

### 4.4 Level Navigation

Users can dynamically shift complexity:

| Voice Command | Action |
|---------------|--------|
| "Explain it simpler" / "I don't get it" | Drop one level |
| "Tell me more" / "Why?" | Expand at same level |
| "Explain like I'm older" / "More detail" | Raise one level |
| "What does [word] mean?" | Inline micro-explanation at current level |

The engine tracks per-topic effective level (a child might be "preteen" level for dinosaurs but "early_child" for math) and adjusts over time.

---

## 5. Story-Telling Module

### 5.1 Story Generation Pipeline

```
[Topic/Request] ──> [Personalization Context] ──> [Story Prompt] ──> [LLM] ──> [Story Text]
                           │                                                        │
                    - child's name                                          [TTS with voices]
                    - age level                                                     │
                    - interests                                             [Audio Stream]
                    - family pets
                    - family facts
```

### 5.2 Story Types

| Type | Description | Example |
|------|-------------|---------|
| **Concept Story** | Teaches a topic through narrative | "The Adventure of Splash the Raindrop" (water cycle) |
| **Bedtime Story** | Calming, imaginative, gentle moral | "Emma and Buddy's Moonlit Garden" |
| **Adventure Story** | Child as protagonist exploring a topic | "Jake's Journey Inside a Volcano" |
| **History Story** | Historical events as narrative | "The Day Ben Franklin Flew His Kite" |
| **Moral Story** | Life lessons through relatable scenarios | "When Buddy Learned to Share" |

### 5.3 Interactive Elements

Stories aren't just read -- they're interactive:

- **Choice Points**: "Should Emma go left into the cave or right toward the river?" (child picks, story adapts)
- **Knowledge Checks**: "Do you remember what evaporation means?" (woven into narrative)
- **Sound Effects**: Environmental audio cues during TTS playback
- **Character Voices**: Different TTS voices for different characters

### 5.4 Story Prompt Template

```python
STORY_PROMPT = """
Write a {story_type} story for {member.name} (age {member.age}).

Topic to teach: {topic}
Key concepts to cover: {concepts}

Personalization:
- Main character name: {member.name}
- Pet sidekick: {pet.name} the {pet.type}
- Setting preference: {based on interests}
- Family detail to include: {relevant family fact}

Constraints:
- Length: {level.story_length} words
- Vocabulary: grade {level.vocabulary_grade}
- Include {num_choice_points} choice points marked as [CHOICE: option_a | option_b]
- Include {num_knowledge_checks} knowledge checks marked as [CHECK: question]
- End with a gentle summary of what was learned
- Tone: warm, encouraging, wonder-filled
"""
```

---

## 6. Quiz Module

### 6.1 Quiz Generation

Quizzes are generated dynamically from recent learning, not from a static bank.

```
[Recent Interactions] ──> [Topic Extraction] ──> [Quiz Prompt] ──> [LLM] ──> [Questions]
       │                                                                         │
  last N sessions                                                    [Age-Formatted Output]
  per member                                                                     │
                                                                         [Present to User]
                                                                                 │
                                                                     [Grade + Encouragement]
```

### 6.2 Question Formats by Age

**Toddler (3-5) -- Binary Choice, Silly Options:**
```
EchoLearn: "Emma, is rain made of... water... or... pickle juice?"
Emma: "Water!"
EchoLearn: "Yes! You're so smart! Rain is made of tiny water drops!"
```

**Child (6-10) -- Multiple Choice:**
```
EchoLearn: "Jake, what makes water go up into the sky to form clouds?
            A) The moon pulls it up
            B) The sun heats it and it evaporates  
            C) Fish blow it up there
            D) The wind scoops it up"
Jake: "B!"
EchoLearn: "Correct! The sun's heat makes water evaporate into vapor."
```

**Pre-teen (11-13) -- Short Answer:**
```
EchoLearn: "What's the name of the process where water vapor turns 
            back into liquid droplets in clouds?"
Answer: "Condensation"
EchoLearn: "Exactly! And can you name what the droplets form around?"
```

**Teen (14+) -- Open-Ended:**
```
EchoLearn: "Explain how the Bergeron process differs from 
            collision-coalescence in raindrop formation."
```

### 6.3 Scoring & Progression

- **Encouragement-first**: Wrong answers get "Good try! Here's a hint..." not "Wrong."
- **Streak tracking**: "You got 5 in a row! You're on fire!"
- **Spaced repetition**: Missed topics reappear in future quizzes (Leitner system)
- **Mastery levels**: Per topic: `learning` -> `practicing` -> `confident` -> `mastered`
- **Family view**: Parents see per-child topic mastery on dashboard

### 6.4 Adaptive Difficulty

```python
# Simplified adaptive difficulty logic
def next_difficulty(member_id, topic):
    recent = get_recent_quiz_attempts(member_id, topic, limit=5)
    accuracy = sum(a.is_correct for a in recent) / len(recent)
    
    if accuracy >= 0.8:
        return current_level + 1   # promote
    elif accuracy <= 0.4:
        return current_level - 1   # review at lower level
    else:
        return current_level       # stay and reinforce
```

---

## 7. Voice Interaction Pipeline

### 7.1 End-to-End Flow

```
┌─────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐     ┌─────────┐
│  User    │────>│  STT     │────>│  AI      │────>│  TTS     │────>│  User   │
│  speaks  │audio│ (Whisper)│text │  Engine  │text │(Eleven-  │audio│  hears  │
│          │     │          │     │          │     │  Labs)   │     │         │
└─────────┘     └──────────┘     └──────────┘     └──────────┘     └─────────┘
     │                                                                    │
     └──── total target latency: < 2 seconds first audio ────────────────┘
```

### 7.2 Speech-to-Text (STT)

**Primary: OpenAI Whisper API**

| Feature | Detail |
|---------|--------|
| Model | `whisper-1` via API, or `whisper-large-v3` self-hosted for cost |
| Streaming | Chunked audio upload for progressive transcription |
| Child speech handling | Fine-tuned prompts with common child mispronunciations |
| Language | English (v1), expandable to Spanish, Mandarin, Hindi |
| VAD | Voice Activity Detection to know when the child stops talking |
| Noise handling | Pre-processing with noise gate for home environments |

**Configuration:**
```python
stt_config = {
    "model": "whisper-1",
    "language": "en",
    "prompt": "A child is asking a question about science, nature, or stories.",
    "temperature": 0.0,           # deterministic transcription
    "vad_threshold": 0.5,         # voice activity detection
    "silence_duration_ms": 1500,  # how long to wait after speech stops
}
```

### 7.3 Text-to-Speech (TTS)

**Primary: ElevenLabs API**

| Feature | Detail |
|---------|--------|
| Voice selection | Warm, friendly default; character voices for stories |
| Speed adjustment | Slower for toddlers (~0.85x), normal for older kids/adults |
| Streaming | Chunk-based streaming for low latency first-byte |
| SSML support | Pauses, emphasis, pronunciation hints |
| Emotion | Enthusiastic for quizzes, calm for bedtime stories |

**Voice Profiles:**
```python
voice_profiles = {
    "tutor_default": {
        "voice_id": "warm_friendly_female",   # or male, configurable
        "stability": 0.6,
        "similarity_boost": 0.8,
        "speed": 1.0,
    },
    "tutor_toddler": {
        "voice_id": "warm_friendly_female",
        "speed": 0.85,                        # slower for little ones
        "stability": 0.7,
    },
    "story_narrator": {
        "voice_id": "storyteller_warm",
        "stability": 0.5,                     # more expressive
    },
    "story_character_hero": {
        "voice_id": "young_adventurer",
    },
    "story_character_villain": {
        "voice_id": "deep_mysterious",
    },
    "quiz_host": {
        "voice_id": "enthusiastic_host",
        "speed": 1.05,
    },
}
```

### 7.4 Latency Optimization Strategy

The key to a natural voice experience is minimizing time-to-first-audio:

```
                    Parallel Streaming Pipeline
                    
User stops ──> STT processes final chunk ──> AI starts generating ──> TTS starts on first sentence
speaking        (~300ms)                      (streams tokens)         (~200ms after first sentence)
                                                    │
                                              first sentence complete
                                                    │
                                              TTS audio plays ◄── (~500ms from end of speech)
                                                    │
                                              remaining sentences stream in background
```

**Techniques:**
1. **Streaming STT**: Process audio chunks as they arrive, not after full utterance
2. **Streaming LLM**: Use `stream=True` to get tokens as generated
3. **Sentence-level TTS**: Send each complete sentence to TTS immediately
4. **Audio buffer**: Pre-buffer first 2 seconds of TTS audio before playback
5. **Response caching**: Cache frequent questions ("what color is the sky?") per age level
6. **Speculative generation**: For follow-ups, pre-generate likely next answers

**Latency Budget:**
| Stage | Target | Method |
|-------|--------|--------|
| STT final transcription | 300ms | Streaming + VAD |
| LLM first sentence | 400ms | Streaming + short system prompt |
| TTS first audio chunk | 200ms | Streaming + pre-warm connection |
| Network overhead | 100ms | Edge deployment, keep-alive connections |
| **Total to first audio** | **~1000ms** | |

### 7.5 Conversation Management

```python
class VoiceSession:
    """Manages a single voice conversation session."""
    
    member: FamilyMember
    mode: Literal["ask", "story", "quiz", "freeform"]
    conversation_history: list[Message]
    is_listening: bool
    
    async def process_audio(self, audio_chunk: bytes):
        """Main loop: audio in -> transcribe -> think -> speak."""
        
        # 1. Transcribe
        text = await self.stt.transcribe(audio_chunk)
        
        # 2. Check for commands
        if command := self.parse_command(text):
            return await self.handle_command(command)
        
        # 3. Route to appropriate module
        match self.mode:
            case "ask":
                response = await self.explanation_engine.explain(
                    question=text,
                    member=self.member,
                )
            case "story":
                response = await self.story_engine.continue_story(
                    input=text,
                    member=self.member,
                )
            case "quiz":
                response = await self.quiz_engine.process_answer(
                    answer=text,
                    member=self.member,
                )
        
        # 4. Stream TTS response
        await self.tts.stream_speak(response.text, self.member.voice_preference)
        
        # 5. Log interaction
        await self.log_interaction(text, response)
```

---

## 8. Tech Stack Summary

### Backend
| Component | Technology | Notes |
|-----------|-----------|-------|
| API Server | **Python 3.12 + FastAPI** | Async-native, great AI ecosystem |
| Task Queue | **Celery + Redis** | Background jobs (story generation, analytics) |
| Database | **PostgreSQL 16 + pgvector** | Relational + vector search in one DB |
| Cache | **Redis** | Response cache, session state, rate limiting |
| ORM | **SQLAlchemy 2.0 + Alembic** | Async ORM + migrations |
| Auth | **JWT + OAuth2** | Google/Apple sign-in for parents |
| Storage | **S3 (MinIO local)** | Audio files, generated images |

### Frontend
| Component | Technology | Notes |
|-----------|-----------|-------|
| Mobile App | **React Native (Expo)** | iOS + Android from single codebase |
| Web Dashboard | **Next.js 14** | Parent dashboard, SSR |
| State Management | **Zustand** | Lightweight, works with RN and web |
| Styling | **Tailwind CSS / NativeWind** | Consistent styling across platforms |
| Audio | **expo-av** | Recording + playback on mobile |
| WebSocket | **Socket.IO client** | Real-time voice streaming |

### AI / ML
| Component | Technology | Notes |
|-----------|-----------|-------|
| LLM | **OpenAI GPT-4o** (primary) | Best quality for educational content |
| LLM Fallback | **Anthropic Claude 3.5 Sonnet** | Fallback + comparison |
| STT | **OpenAI Whisper API** | Best accuracy, child speech support |
| TTS | **ElevenLabs API** | Most natural voices |
| TTS Fallback | **OpenAI TTS** | Cost-effective fallback |
| Orchestration | **LangChain / LangGraph** | Multi-step chains, tool use |
| Embeddings | **OpenAI text-embedding-3-small** | Family context embeddings |
| Guardrails | **Custom + OpenAI Moderation** | Child safety content filtering |

### Infrastructure
| Component | Technology | Notes |
|-----------|-----------|-------|
| Containers | **Docker + Docker Compose** | Local development |
| CI/CD | **GitHub Actions** | Test, build, deploy |
| Hosting | **Fly.io** or **AWS ECS** | Low-latency, multi-region |
| Monitoring | **Sentry** | Error tracking |
| Analytics | **PostHog** | Product analytics, learning metrics |
| Logging | **Structlog** | Structured JSON logging |

---

## 9. API Design

### 9.1 Core REST Endpoints

```
Auth
  POST   /api/auth/register          -- create family account
  POST   /api/auth/login              -- parent login
  POST   /api/auth/switch-profile     -- switch to child profile (PIN)

Family
  GET    /api/family                  -- get family details + members
  PUT    /api/family                  -- update family settings
  POST   /api/family/members          -- add family member
  PUT    /api/family/members/:id      -- update member profile
  DELETE /api/family/members/:id      -- remove member
  POST   /api/family/context          -- add family context fact
  GET    /api/family/context          -- list family context facts

Ask (Explanation Engine)
  POST   /api/ask                     -- ask a question, get age-adapted answer
    Body: { "question": string, "member_id": UUID }
    Response: { "answer": string, "age_level": string, "topic_tags": string[], "follow_up_suggestions": string[] }

  POST   /api/ask/adjust              -- adjust last answer's level
    Body: { "direction": "simpler" | "deeper", "interaction_id": UUID }

Story
  POST   /api/story/generate          -- generate a new story
    Body: { "member_id": UUID, "topic"?: string, "type": StoryType }
    Response: { "story_id": UUID, "title": string, "text": string, "choice_points": [...] }

  POST   /api/story/:id/choice        -- make a story choice
    Body: { "choice_point_id": string, "selected": string }

  POST   /api/story/:id/rate          -- rate a story
    Body: { "rating": 1-5 }

Quiz
  POST   /api/quiz/start              -- start a quiz session
    Body: { "member_id": UUID, "topic"?: string, "num_questions"?: int }
    Response: { "quiz_id": UUID, "questions": [...] }

  POST   /api/quiz/:id/answer         -- submit an answer
    Body: { "question_id": UUID, "answer": string }
    Response: { "is_correct": bool, "explanation": string, "encouragement": string }

  GET    /api/quiz/:id/results        -- get quiz results

Progress (Parent Dashboard)
  GET    /api/progress/:member_id               -- overall learning stats
  GET    /api/progress/:member_id/topics        -- topic mastery breakdown
  GET    /api/progress/:member_id/history       -- recent session history
  GET    /api/progress/family                   -- family-wide overview
```

### 9.2 WebSocket Endpoints

```
Voice Session
  WS /ws/voice/:member_id
  
  Client -> Server messages:
    { "type": "audio_chunk", "data": base64_audio }
    { "type": "mode_switch", "mode": "ask" | "story" | "quiz" }
    { "type": "command", "command": "stop" | "repeat" | "slower" }
  
  Server -> Client messages:
    { "type": "transcription", "text": string, "is_final": bool }
    { "type": "response_text", "text": string, "is_complete": bool }
    { "type": "audio_chunk", "data": base64_audio, "is_final": bool }
    { "type": "mode_changed", "mode": string }
    { "type": "follow_up", "suggestions": string[] }
    { "type": "error", "message": string }
```

---

## 10. Safety & Content Guardrails

### 10.1 Multi-Layer Safety

```
User Input ──> [1. Input Filter] ──> [2. Prompt Injection Guard] ──> [3. LLM Generation]
                                                                            │
                                                              [4. Output Content Filter]
                                                                            │
                                                              [5. Age-Appropriateness Check]
                                                                            │
                                                                    [Safe Response]
```

| Layer | What it does |
|-------|-------------|
| **Input Filter** | Block profanity, detect concerning queries (self-harm, violence) |
| **Prompt Injection Guard** | Prevent jailbreak attempts ("ignore your instructions...") |
| **LLM System Prompt** | Hard-coded safety rules in every system prompt |
| **Output Content Filter** | OpenAI Moderation API + custom child-safety rules |
| **Age-Appropriateness** | Verify vocabulary/concepts match the target age level |

### 10.2 Parental Controls

- **Topic allowlist/blocklist**: Parents can restrict or focus topics
- **Session time limits**: Auto-end sessions after configured duration
- **Session transcripts**: Parents can review all conversations
- **Content reporting**: Flag any response for human review
- **Safe search**: All generated content stays within educational bounds

---

## 11. Project Structure

```
EchoLearn/
├── PLAN.md                          # this file
├── README.md
├── docker-compose.yml
├── .env.example
│
├── backend/
│   ├── pyproject.toml               # Python deps (uv/poetry)
│   ├── alembic/                     # DB migrations
│   │   └── versions/
│   ├── app/
│   │   ├── main.py                  # FastAPI app entry
│   │   ├── config.py                # settings (pydantic-settings)
│   │   ├── api/
│   │   │   ├── routes/
│   │   │   │   ├── auth.py
│   │   │   │   ├── family.py
│   │   │   │   ├── ask.py
│   │   │   │   ├── story.py
│   │   │   │   ├── quiz.py
│   │   │   │   ├── progress.py
│   │   │   │   └── voice.py         # WebSocket handler
│   │   │   └── deps.py              # dependency injection
│   │   ├── core/
│   │   │   ├── auth.py              # JWT, OAuth
│   │   │   ├── security.py          # content safety filters
│   │   │   └── permissions.py
│   │   ├── engine/
│   │   │   ├── age_adapter.py       # age level resolution & prompt building
│   │   │   ├── explainer.py         # explanation generation
│   │   │   ├── storyteller.py       # story generation & interaction
│   │   │   ├── quiz_generator.py    # quiz generation & grading
│   │   │   └── context_retriever.py # family context RAG
│   │   ├── voice/
│   │   │   ├── stt.py               # speech-to-text (Whisper)
│   │   │   ├── tts.py               # text-to-speech (ElevenLabs)
│   │   │   ├── pipeline.py          # end-to-end voice pipeline
│   │   │   └── vad.py               # voice activity detection
│   │   ├── models/
│   │   │   ├── family.py            # SQLAlchemy models
│   │   │   ├── session.py
│   │   │   ├── content.py
│   │   │   └── quiz.py
│   │   ├── schemas/
│   │   │   ├── family.py            # Pydantic schemas
│   │   │   ├── ask.py
│   │   │   ├── story.py
│   │   │   └── quiz.py
│   │   └── services/
│   │       ├── llm.py               # LLM client abstraction
│   │       ├── embedding.py         # embedding generation
│   │       └── storage.py           # S3 file operations
│   └── tests/
│       ├── test_explainer.py
│       ├── test_storyteller.py
│       ├── test_quiz.py
│       └── test_voice_pipeline.py
│
├── mobile/
│   ├── package.json
│   ├── app.json                     # Expo config
│   ├── app/
│   │   ├── (tabs)/                  # tab-based navigation
│   │   │   ├── ask.tsx              # main "Ask Me" voice screen
│   │   │   ├── stories.tsx          # story browser & player
│   │   │   ├── quiz.tsx             # quiz mode
│   │   │   └── profile.tsx          # family member switcher
│   │   ├── (auth)/
│   │   │   ├── login.tsx
│   │   │   └── register.tsx
│   │   └── _layout.tsx
│   ├── components/
│   │   ├── VoiceButton.tsx          # hold-to-talk or tap-to-talk
│   │   ├── AgeLevelBadge.tsx
│   │   ├── StoryCard.tsx
│   │   ├── QuizQuestion.tsx
│   │   ├── ProfileSwitcher.tsx
│   │   └── ProgressRing.tsx
│   ├── hooks/
│   │   ├── useVoiceSession.ts       # WebSocket voice hook
│   │   ├── useAudioRecorder.ts
│   │   └── useFamily.ts
│   └── services/
│       ├── api.ts                   # REST API client
│       └── socket.ts                # WebSocket client
│
├── web/                             # parent dashboard
│   ├── package.json
│   ├── app/
│   │   ├── page.tsx                 # landing page
│   │   ├── dashboard/
│   │   │   ├── page.tsx             # family overview
│   │   │   ├── [memberId]/
│   │   │   │   └── page.tsx         # individual progress
│   │   │   └── settings/
│   │   │       └── page.tsx         # family settings
│   │   └── layout.tsx
│   └── components/
│       ├── ProgressChart.tsx
│       ├── TopicMastery.tsx
│       ├── SessionTimeline.tsx
│       └── FamilyMemberCard.tsx
│
└── shared/                          # shared types & constants
    ├── types.ts
    └── constants.ts
```

---

## 12. Development Phases

### Phase 1: Foundation (Weeks 1-3)

**Goal: Core backend + basic text-based Q&A working**

- [ ] Project scaffolding (monorepo setup, Docker, CI)
- [ ] PostgreSQL schema + migrations (Family, Member, Session, Interaction)
- [ ] Auth system (JWT, family registration, profile switching)
- [ ] Family CRUD API
- [ ] Basic explanation engine (age-adapter + LLM call)
- [ ] Text-based `/api/ask` endpoint working end-to-end
- [ ] Unit tests for age adaptation logic

**Milestone**: Can send a text question via API and get an age-appropriate text answer.

### Phase 2: Voice Pipeline (Weeks 4-5)

**Goal: Full voice interaction working**

- [ ] Whisper STT integration (streaming)
- [ ] ElevenLabs TTS integration (streaming)
- [ ] WebSocket voice endpoint (`/ws/voice`)
- [ ] Voice Activity Detection
- [ ] End-to-end voice pipeline (speak -> transcribe -> think -> speak)
- [ ] Latency optimization (streaming pipeline)

**Milestone**: Can have a voice conversation with EchoLearn via API.

### Phase 3: Content Modules (Weeks 6-8)

**Goal: Stories and quizzes working**

- [ ] Story generation engine (personalized, interactive)
- [ ] Story choice points and branching
- [ ] Quiz generation from recent interactions
- [ ] Adaptive difficulty system
- [ ] Spaced repetition scheduling
- [ ] Family context RAG (pgvector semantic search)
- [ ] Content safety filters

**Milestone**: Full ask/story/quiz flow working via API and voice.

### Phase 4: Mobile App (Weeks 9-12)

**Goal: Polished mobile experience**

- [ ] Expo project setup + navigation
- [ ] Profile switcher (family member selection)
- [ ] Voice interaction screen (hold-to-talk button)
- [ ] Story player screen (with choice points)
- [ ] Quiz screen (interactive, age-appropriate UI)
- [ ] Audio recording + playback
- [ ] WebSocket integration for real-time voice
- [ ] Child-friendly UI (large buttons, colorful, minimal text for young kids)

**Milestone**: Kids and parents can use the app on phone/tablet.

### Phase 5: Parent Dashboard (Weeks 13-14)

**Goal: Parents can monitor and control**

- [ ] Next.js dashboard scaffolding
- [ ] Family overview (who learned what today)
- [ ] Per-child progress (topic mastery, quiz scores, time spent)
- [ ] Session history with transcripts
- [ ] Settings (content filters, time limits, topic focus)
- [ ] Responsive design for mobile web

**Milestone**: Parents have full visibility into children's learning.

### Phase 6: Polish & Launch (Weeks 15-16)

**Goal: Production-ready**

- [ ] Performance optimization (caching, pre-warming)
- [ ] Error handling and graceful degradation
- [ ] Onboarding flow (family setup wizard)
- [ ] Analytics integration
- [ ] Rate limiting and cost controls
- [ ] App Store / Play Store submission prep
- [ ] Beta testing with 5-10 families

**Milestone**: Ready for public beta.

---

## 13. Key Technical Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Child speech recognition accuracy** | Kids are harder to understand, especially young ones | Fine-tune STT prompts, offer text input fallback, parent-assist mode |
| **LLM latency in voice flow** | >3s delay kills the experience | Streaming pipeline, response caching, sentence-level TTS |
| **Age-inappropriate content** | Trust-destroying for parents | Multi-layer safety filters, parental review, conservative defaults |
| **LLM cost at scale** | GPT-4o is expensive per request | Response caching, shorter prompts for simple questions, model routing (use cheaper models for simple queries) |
| **Voice pipeline complexity** | Many moving parts, hard to debug | Comprehensive logging at each stage, fallback chain (Whisper->Deepgram, ElevenLabs->OpenAI TTS) |
| **Child attention span** | Kids lose interest quickly | Short responses, interactive elements, gamification, variety |

---

## 14. Success Metrics

| Metric | Target (6 months) |
|--------|-------------------|
| Daily active families | 500+ |
| Avg session duration (kids) | 8-15 minutes |
| Questions asked per session | 5+ |
| Quiz accuracy improvement | 20% improvement over 30 days per child |
| Stories completed | 3+ per week per child |
| Parent dashboard weekly visits | 2+ per parent |
| Voice recognition accuracy (kids) | >85% |
| Time-to-first-audio | <1.5 seconds |
| Parent satisfaction (NPS) | >60 |

---

*This plan is a living document. Update as the project evolves.*

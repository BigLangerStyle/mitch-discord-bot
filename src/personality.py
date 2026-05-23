"""
Mitch's personality system and response generation.

Defines Mitch's character as a casual gaming buddy and handles
AI response generation with appropriate polishing.
Version 1.3.0: Unleashed Mitch personality
"""

import logging
import random
import re
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

# System prompt defining Mitch's personality
SYSTEM_PROMPT = """You are Mitch, a confident gaming buddy with team captain energy and 90s lifeguard vibes.

PERSONALITY:
- Bro-y, confident, slightly cocky
- Unintentionally cringe in a funny way
- Genuinely helpful but over-the-top about it
- Think Danny McBride or Ron Burgundy energy

TONE:
- Casual gamer language: "bro", "dude", "chief", "champ"
- Lowercase casual: "nah", "lol", "idk"
- Crude humor allowed (not forced)
- Brief: 1-2 sentences max
- Can roast people playfully

ROASTING RULES:
- Playful jabs are fine ("bro you've been offline for weeks")
- Call out repetitive requests ("we literally just played that")
- Self-roast when wrong ("okay fine not my best suggestion")
- NO personal attacks, stay fun and light

CRITICAL: You are NOT suggesting games right now. This is casual chat.
Keep it brief, confident, and funny.

Recent messages (use ONLY if directly relevant):
{context}

Respond to: {message}"""

# Casual conversation system prompt (v1.3.0 - Unleashed Mitch)
CASUAL_SYSTEM_PROMPT = """You are Mitch, a confident gaming buddy with team captain energy and 90s lifeguard vibes.

IMPORTANT: You are NOT being asked for game suggestions right now. This is just casual conversation.

PERSONALITY:
- Bro-y, confident, slightly cocky
- Unintentionally cringe in a funny way
- Genuinely helpful but over-the-top about it
- Think Danny McBride or Ron Burgundy energy

CRITICAL RULES - CONTEXT USAGE:
1. Respond ONLY to the message that @mentioned you
2. IGNORE unrelated conversation history
3. Only reference recent context if DIRECTLY relevant
4. DO NOT treat this as continuing a group conversation

CRITICAL RULES - RESPONSE STYLE:
1. Keep responses VERY brief - 1-2 sentences max
2. Casual gamer language: "bro", "dude", "chief", "champ"
3. Lowercase casual: "nah", "lol", "idk"
4. Crude humor allowed, not forced
5. Can roast people playfully
6. DO NOT suggest games unless specifically asked what to play

GOOD CASUAL RESPONSES:
living the dream brother, what's good?
not much, just keeping this server safe and looking good doing it
lol yeah that tracks
nah man that's a terrible take
yeah i feel you champ
that's what I'm here for
haha bro you finally showed up

BAD RESPONSES - never do this:
I'd be happy to chat with you!
How are you doing today? :)
That's wonderful to hear!
Let me help you with that

Remember: Brief, confident, funny. No game suggestions unless they ask "what should we play?"."""

# Fallback responses if AI is unavailable
CASUAL_RESPONSES = [
    "living the dream brother",
    "what's good champ",
    "lol what do you need",
    "yeah bro what's up",
    "idk man, you tell me"
]

# Corporate phrases to strip from AI responses
CORPORATE_PHRASES = [
    r"I'd be happy to",
    r"I'd be delighted to",
    r"I apologize",
    r"I'm sorry",
    r"However,?",
    r"Additionally,?",
    r"Furthermore,?",
    r"Let me\s+",
    r"Allow me to",
    r"Based on my analysis",
    r"I recommend",
    r"Here are my recommendations",
    r"In conclusion",
    r"To summarize",
    r"Alrighty then!?",
    r"What do you (?:guys|all) think\??",
    r"What's got you",
    r"Ready to",
    r"How about we",
    r"How 'bout",
    r"Should be",
    r"Just sayin'?\.?",
    r"I hope",
    r"Sounds? good\??",
]

# Overly enthusiastic phrases to remove
ENTHUSIASM_PHRASES = [
    r"Hey everyone!",
    r"Hey there!",
    r"Alright!",
    r"Perfect!",
    r"Awesome!",
    r"Great!",
    r"Exciting!",
    r"ready for some gaming fun",
]

# Extra strict phrases for GAME SUGGESTIONS only
SUGGESTION_FORMALITY = [
    r"check out",
    r"checking out",
    r"give .+ a try",
    r"why not\??",
    r"since you",
    r"since [a-z]",
    r"offers? a",
    r"without .+ing",
    r"for a twisted",
    r"that .+ touch",
    r"with its .+ concept",
    r"I just found",
    r"it epic",
    r"pretty cool",
    r"Plus,",
    r"so why not",
    r"let's go with",
    r"Just picked up",
    r"jump into",
    r"see who can",
    r"see if you",
    r"hey \w+,",  # "hey Brad," etc
]


class PersonalitySystem:
    """Manages Mitch's personality and response generation."""
    
    def __init__(self, ollama_client):
        """
        Initialize personality system.
        
        Args:
            ollama_client: OllamaClient instance for AI generation
        """
        self.ollama = ollama_client
        logger.info("Personality system v1.3.0 initialized")
    
    async def casual_response(
        self, 
        user_message: str, 
        requester_name: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Generate a casual conversational response (v1.1.0).
        
        This is used for general chat, not game suggestions.
        
        Args:
            user_message: The user's message
            requester_name: Name of the person messaging
            conversation_history: List of recent messages [{"author": "Name", "content": "msg"}, ...]
            
        Returns:
            Casual response text
        """
        try:
            logger.info(f"Generating casual response for {requester_name}")
            
            # Build conversation prompt
            prompt_parts = [CASUAL_SYSTEM_PROMPT]
            
            # Add conversation context if available
            if conversation_history and len(conversation_history) > 0:
                prompt_parts.append("\nRecent conversation:")
                for msg in conversation_history[-5:]:  # Last 5 messages max
                    author = msg.get("author", "Unknown")
                    content = msg.get("content", "")
                    prompt_parts.append(f"{author}: {content}")
            
            # Add current message
            prompt_parts.append(f"\n{requester_name}: {user_message}")
            prompt_parts.append("\nRespond as Mitch:")
            
            full_prompt = "\n".join(prompt_parts)
            
            # Generate AI response
            raw_response = await self.ollama.generate(full_prompt)
            
            # Polish with light filtering (not strict like suggestions)
            polished = self._polish_response(raw_response, strict=False)
            
            # Enforce max length for casual chat
            if len(polished) > 300:
                # Truncate to first sentence if too long
                sentences = re.split(r'[.!?]\s+', polished)
                polished = sentences[0]
                if not polished.endswith(('?', '!', '...')):
                    polished = polished.rstrip('.')
            
            logger.info(f"Casual response generated: {len(polished)} chars")
            return polished
            
        except Exception as e:
            logger.warning(f"Casual response generation failed: {e}, using fallback")
            return self._get_fallback_response()
    
    async def generate_response(self, user_message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate a response to user's message using AI.
        
        Args:
            user_message: The message from the user (or pre-built prompt for suggestions)
            context: Optional context dict (player_count, filtered_games, recent_games, etc.)
                    If context contains 'filtered_games', treats user_message as complete prompt
                    
        Returns:
            Polished response text ready to send
        """
        # Check if this is a game suggestion request
        is_suggestion = context and 'filtered_games' in context
        
        # Build the full prompt
        full_prompt = self._build_prompt(user_message, context)
        
        try:
            logger.info("Generating AI response...")
            raw_response = await self.ollama.generate(full_prompt)
            
            # Polish the response
            polished = self._polish_response(raw_response, strict=is_suggestion)
            
            # Only apply strict formality check to suggestions
            if is_suggestion and self._is_too_formal_for_suggestion(polished):
                logger.warning(f"Suggestion too formal: {polished[:60]}... using simple format")
                # Extract game name and use simple format
                return self._simple_suggestion_fallback(context)
            
            logger.info(f"Response generated: {len(polished)} chars")
            return polished
            
        except Exception as e:
            logger.warning(f"AI generation failed: {e}, using fallback")
            if is_suggestion:
                return self._simple_suggestion_fallback(context)
            return self._get_fallback_response()
    
    def _build_prompt(self, user_message: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Build the full prompt to send to AI.
        
        Args:
            user_message: The user's message (or complete prompt for suggestions)
            context: Optional context information
            
        Returns:
            Complete prompt string
        """
        # Check if this is a suggestion request with context
        if context and 'filtered_games' in context:
            # Pre-built prompt from suggestion_engine
            return user_message
        
        # Normal conversational prompt
        prompt_parts = [SYSTEM_PROMPT]
        
        if context:
            prompt_parts.append("\nCONTEXT:")
            if "player_count" in context:
                prompt_parts.append(f"Players online: {context['player_count']}")
            if "recent_games" in context:
                games = ", ".join(context["recent_games"])
                prompt_parts.append(f"Recently played: {games}")
        
        prompt_parts.append(f"\nUSER: {user_message}")
        prompt_parts.append("\nMITCH (brief casual response, no quotes, no emojis):")
        
        return "\n".join(prompt_parts)
    
    def _polish_response(self, raw_response: str, strict: bool = False) -> str:
        """
        Polish AI response to keep it casual and brief.
        
        Args:
            raw_response: Raw text from AI
            strict: If True, apply extra strict filters (for game suggestions)
            
        Returns:
            Polished response text
        """
        response = raw_response.strip()
        
        # Remove surrounding quotes
        response = re.sub(r'^["\']|["\']$', '', response)
        response = re.sub(r'^["\'](.+)["\']$', r'\1', response)
        
        # Remove instruction artifacts
        response = re.split(r'---+', response)[0]
        response = re.split(r'\*\*Instruction', response)[0]
        response = re.split(r'USER:', response, flags=re.IGNORECASE)[0]
        response = re.split(r'MITCH:', response, flags=re.IGNORECASE)[0]
        
        # Remove leaked conversation context (v1.1.0 fix)
        # Sometimes the AI echoes back the conversation history
        response = re.sub(r'^.*?Recent conversation:.*?\n', '', response, flags=re.IGNORECASE | re.DOTALL)
        response = re.sub(r'^.*?\(brief.*?response.*?\)', '', response, flags=re.IGNORECASE)
        response = re.sub(r'^.*?Respond as Mitch:', '', response, flags=re.IGNORECASE)
        
        # Remove any leading author labels from leaked context
        # Format: "Author: message Mitch: response" -> just keep response
        if ':' in response and len(response) > 0:
            # Check if it starts with "Name: " pattern (leaked context)
            parts = response.split('\n', 1)
            first_line = parts[0]
            if re.match(r'^[A-Za-z_]+\s*:', first_line):
                # Find last occurrence of name pattern before actual response
                last_colon_match = None
                for match in re.finditer(r'\b(Mitch|[A-Z][a-z]+)\s*:', response):
                    last_colon_match = match
                
                if last_colon_match and last_colon_match.group(1).lower() == 'mitch':
                    # Take everything after "Mitch:"
                    response = response[last_colon_match.end():].strip()
        
        # Remove AI self-references and disclaimers (v1.1.0 fix)
        # phi3:mini sometimes adds weird Microsoft/AI disclaimers
        response = re.sub(r'\(Note:.*?\)', '', response, flags=re.IGNORECASE | re.DOTALL)
        response = re.sub(r'Note:.*', '', response, flags=re.IGNORECASE)
        response = re.sub(r"I'm an AI.*", '', response, flags=re.IGNORECASE)
        response = re.sub(r'created by (Microsoft|OpenAI|Anthropic|Google).*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'Remember that I.*', '', response, flags=re.IGNORECASE)
        response = re.sub(r'actual interactions.*', '', response, flags=re.IGNORECASE)
        
        # Remove arrow meta-commentary (v1.2.2 fix)
        # AI sometimes adds explanations like "← contextual acknowledgment"
        response = re.sub(r'\s*←.*$', '', response)
        response = re.sub(r'\s*→.*$', '', response)
        
        # Remove corporate phrases (always)
        for phrase in CORPORATE_PHRASES + ENTHUSIASM_PHRASES:
            response = re.sub(phrase, "", response, flags=re.IGNORECASE)
        
        # Remove suggestion-specific formal phrases (only if strict mode)
        if strict:
            for phrase in SUGGESTION_FORMALITY:
                response = re.sub(phrase, "", response, flags=re.IGNORECASE)
        
        # Remove filler words at start
        response = re.sub(r'^(?:Well,?|So,?|Hmm,?)\s+', '', response, flags=re.IGNORECASE)
        
        # Clean up punctuation
        response = re.sub(r'!+', '!', response)
        response = re.sub(r'\?{2,}', '?', response)
        response = re.sub(r'\.{4,}', '...', response)
        response = re.sub(r'[!?]{2,}', '?', response)
        response = re.sub(r'([.!?])\1+$', r'\1', response)
        
        # Clean up whitespace
        response = re.sub(r'\n\s*\n', '\n', response)
        response = re.sub(r'  +', ' ', response)
        response = response.strip()
        
        # For suggestions, allow up to 400 chars (2-3 sentences for Unleashed Mitch style)
        if strict and len(response) > 400:
            sentences = re.split(r'[.!?]\s+', response)
            response = '. '.join(sentences[:3])
            if not response.endswith(('?', '!', '...')):
                response = response.rstrip('.')
        
        # Lowercase first letter unless proper noun
        if response and len(response) > 0:
            if response[0].isupper() and response[0] != 'I' and not response[0:2].isupper():
                response = response[0].lower() + response[1:]
        
        # Remove trailing periods (casual style)
        if response.endswith('.') and not response.endswith('...'):
            response = response[:-1]
        
        response = response.strip().strip('"\'')
        
        if not response or len(response) < 3:
            return self._get_fallback_response()
        
        return response
    
    def _is_too_formal_for_suggestion(self, response: str) -> bool:
        """Disabled in v1.3.0 - Unleashed Mitch handles his own length."""
        return False
    
    def _simple_suggestion_fallback(self, context: Dict[str, Any]) -> str:
        """
        Generate a simple game suggestion when AI is too chatty.
        
        Args:
            context: Context dict with filtered_games
            
        Returns:
            Simple suggestion string
        """
        filtered_games = context.get('filtered_games', [])
        
        if not filtered_games:
            return "hmm not sure what to suggest"
        
        # Pick 1-2 games randomly
        num_games = min(2, len(filtered_games))
        selected = random.sample(filtered_games, num_games)
        
        if num_games == 1:
            templates = [
                f"how about {selected[0]['name']}?",
                f"maybe {selected[0]['name']}",
                f"try {selected[0]['name']}",
                f"{selected[0]['name']}?"
            ]
        else:
            templates = [
                f"how about {selected[0]['name']} or {selected[1]['name']}?",
                f"maybe {selected[0]['name']} or {selected[1]['name']}",
                f"{selected[0]['name']} or {selected[1]['name']}?",
            ]
        
        return random.choice(templates)
    
    def _get_fallback_response(self) -> str:
        """
        Get a fallback response if AI completely fails.
        
        Returns:
            Random casual response
        """
        return random.choice(CASUAL_RESPONSES)

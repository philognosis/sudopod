"""
Text Generator - Generates synthetic text with stylometric protection
"""

import random
import logging
from typing import Dict, List, Any, Optional, Iterator
from dataclasses import dataclass
from enum import Enum

from .base import BaseGenerator, register_generator
from ..models.schemas import (
    TableSchema,
    ColumnSchema,
    SemanticType,
    PrivacyProfile
)
from ..analyzers.pattern_analyzer import PatternProfile

logger = logging.getLogger(__name__)


class SentimentLevel(str, Enum):
    SUPER_POSITIVE = "super_positive"
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    MIXED = "mixed"
    NEGATIVE = "negative"
    SUPER_NEGATIVE = "super_negative"


class FeedbackPersona(str, Enum):
    """Synthetic personas for stylometric protection"""
    FORMAL_MENTOR = "formal_mentor"
    DIRECT_CRITIC = "direct_critic"
    ENTHUSIASTIC_CHEERLEADER = "enthusiastic_cheerleader"
    ANALYTICAL_OBSERVER = "analytical_observer"
    SUPPORTIVE_COACH = "supportive_coach"
    PRAGMATIC_ADVISOR = "pragmatic_advisor"


@dataclass
class TextPattern:
    """Learned text patterns"""
    avg_length: int
    sentiment_distribution: Dict[str, float]
    topic_keywords: List[str]
    common_phrases: List[str]


@register_generator("text")
class TextGenerator(BaseGenerator):
    """
    Generates synthetic text data with stylometric protection.
    Ensures generated text cannot be attributed to real authors.
    """

    def __init__(
        self,
        schema: TableSchema,
        patterns: Dict[str, PatternProfile],
        privacy: PrivacyProfile
    ):
        super().__init__(schema, patterns, privacy)
        self._text_patterns: Dict[str, TextPattern] = {}
        self._feedback_generator = FeedbackGenerator(privacy)

    def train(self, data: List[Dict[str, Any]]) -> bool:
        """Train on text data to learn patterns (not content)"""
        if not data:
            return False

        for column in self.schema.columns:
            if column.semantic_type in [SemanticType.FEEDBACK, SemanticType.EVALUATION]:
                texts = [
                    str(row.get(column.name))
                    for row in data
                    if row.get(column.name)
                ]

                if texts:
                    # Learn length distribution
                    lengths = [len(t) for t in texts]
                    avg_length = sum(lengths) // len(lengths)

                    # Extract common keywords (without memorizing specific phrases)
                    keywords = self._extract_keywords(texts)

                    self._text_patterns[column.name] = TextPattern(
                        avg_length=avg_length,
                        sentiment_distribution=self._analyze_sentiment_distribution(texts),
                        topic_keywords=keywords[:20],
                        common_phrases=[]  # We don't store real phrases
                    )

        self._is_trained = True
        return True

    def generate(self, count: int) -> Iterator[Dict[str, Any]]:
        """Generate synthetic text records"""
        for i in range(count):
            record = {}
            for column in self.schema.columns:
                if column.semantic_type in [SemanticType.FEEDBACK, SemanticType.EVALUATION]:
                    pattern = self._text_patterns.get(column.name)
                    sentiment = self._sample_sentiment(pattern)
                    record[column.name] = self._feedback_generator.generate(
                        sentiment=sentiment,
                        target_length=pattern.avg_length if pattern else 200,
                        keywords=pattern.topic_keywords if pattern else []
                    )
                else:
                    record[column.name] = None

            self._generation_count += 1
            yield record

    def generate_batch(self, count: int) -> List[Dict[str, Any]]:
        return list(self.generate(count))

    def _extract_keywords(self, texts: List[str]) -> List[str]:
        """Extract topic keywords without memorizing specific content"""
        # Simple word frequency analysis
        word_counts: Dict[str, int] = {}
        stopwords = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'shall',
            'can', 'need', 'dare', 'ought', 'used', 'to', 'of', 'in',
            'for', 'on', 'with', 'at', 'by', 'from', 'as', 'into',
            'through', 'during', 'before', 'after', 'above', 'below',
            'between', 'under', 'again', 'further', 'then', 'once',
            'here', 'there', 'when', 'where', 'why', 'how', 'all',
            'each', 'few', 'more', 'most', 'other', 'some', 'such',
            'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than',
            'too', 'very', 'just', 'and', 'but', 'if', 'or', 'because',
            'until', 'while', 'although', 'though', 'this', 'that',
            'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
            'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'its',
            'our', 'their', 'what', 'which', 'who', 'whom', 'whose',
        }

        for text in texts[:100]:  # Sample for efficiency
            words = text.lower().split()
            for word in words:
                # Clean word
                word = ''.join(c for c in word if c.isalnum())
                if word and len(word) > 3 and word not in stopwords:
                    word_counts[word] = word_counts.get(word, 0) + 1

        # Return most common words
        sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:50]]

    def _analyze_sentiment_distribution(self, texts: List[str]) -> Dict[str, float]:
        """Analyze sentiment distribution in texts"""
        # Simple keyword-based sentiment analysis
        positive_words = {
            'excellent', 'great', 'good', 'amazing', 'outstanding',
            'fantastic', 'wonderful', 'exceptional', 'superb', 'brilliant',
            'impressive', 'strong', 'exceeded', 'exceeded', 'positive'
        }
        negative_words = {
            'poor', 'bad', 'disappointing', 'needs improvement', 'lacking',
            'weak', 'insufficient', 'below', 'failed', 'missed',
            'concern', 'issue', 'problem', 'struggle', 'difficult'
        }

        sentiments = {level.value: 0 for level in SentimentLevel}

        for text in texts:
            text_lower = text.lower()
            pos_count = sum(1 for w in positive_words if w in text_lower)
            neg_count = sum(1 for w in negative_words if w in text_lower)

            if pos_count > 3 and neg_count == 0:
                sentiments["super_positive"] += 1
            elif pos_count > neg_count:
                sentiments["positive"] += 1
            elif neg_count > 3 and pos_count == 0:
                sentiments["super_negative"] += 1
            elif neg_count > pos_count:
                sentiments["negative"] += 1
            elif pos_count > 0 and neg_count > 0:
                sentiments["mixed"] += 1
            else:
                sentiments["neutral"] += 1

        # Normalize
        total = sum(sentiments.values())
        if total > 0:
            return {k: v / total for k, v in sentiments.items()}

        return {"neutral": 1.0}

    def _sample_sentiment(self, pattern: Optional[TextPattern]) -> SentimentLevel:
        """Sample sentiment from learned distribution"""
        if pattern and pattern.sentiment_distribution:
            levels = list(pattern.sentiment_distribution.keys())
            weights = list(pattern.sentiment_distribution.values())
            selected = random.choices(levels, weights=weights, k=1)[0]
            return SentimentLevel(selected)

        return random.choice(list(SentimentLevel))


class FeedbackGenerator:
    """
    Generates synthetic feedback with stylometric protection.
    Uses synthetic personas to prevent author attribution.
    """

    # Templates per persona and sentiment
    TEMPLATES = {
        FeedbackPersona.FORMAL_MENTOR: {
            SentimentLevel.SUPER_POSITIVE: [
                "I am exceptionally pleased to report that {name_placeholder} has demonstrated outstanding performance. {achievement}. The quality of work consistently exceeded expectations, and the professional growth observed has been remarkable.",
                "It is with great satisfaction that I document {name_placeholder}'s exemplary contributions. {achievement}. The dedication and competence displayed merit the highest recognition.",
            ],
            SentimentLevel.POSITIVE: [
                "{name_placeholder} has delivered satisfactory results this period. {achievement}. There is clear evidence of professional development and commitment to excellence.",
                "The work produced by {name_placeholder} meets and occasionally exceeds established standards. {achievement}. Continued progress on this trajectory is anticipated.",
            ],
            SentimentLevel.NEUTRAL: [
                "{name_placeholder}'s performance has been adequate and consistent with role expectations. {observation}. Further development opportunities will be discussed in our next meeting.",
                "The review period shows {name_placeholder} meeting basic requirements. {observation}. We will establish specific goals for the coming quarter.",
            ],
            SentimentLevel.MIXED: [
                "While {name_placeholder} has shown strength in certain areas, there are aspects requiring attention. {positive_note}. However, {improvement_area}.",
                "{name_placeholder}'s performance presents a varied picture. {positive_note}, yet {improvement_area}. A balanced development plan is recommended.",
            ],
            SentimentLevel.NEGATIVE: [
                "It is necessary to address certain performance concerns regarding {name_placeholder}. {issue}. A structured improvement plan will be implemented.",
                "The review indicates areas where {name_placeholder}'s performance has not met expectations. {issue}. Specific support and guidance will be provided.",
            ],
            SentimentLevel.SUPER_NEGATIVE: [
                "Significant performance concerns must be documented for {name_placeholder}. {issue}. Immediate corrective action is required, and a performance improvement plan will be enacted.",
                "This review must formally address critical deficiencies in {name_placeholder}'s work. {issue}. Failure to demonstrate substantial improvement may result in further action.",
            ],
        },
        FeedbackPersona.ENTHUSIASTIC_CHEERLEADER: {
            SentimentLevel.SUPER_POSITIVE: [
                "Wow! {name_placeholder} absolutely crushed it! {achievement}. I'm so proud of the incredible work and can't wait to see what's next!",
                "Amazing work by {name_placeholder}! {achievement}. This is exactly the kind of excellence we love to see. Keep shining!",
            ],
            SentimentLevel.POSITIVE: [
                "Great job, {name_placeholder}! {achievement}. Really happy with the progress and excited about the momentum building here!",
                "Solid work from {name_placeholder}! {achievement}. Love seeing the growth and positive energy!",
            ],
            SentimentLevel.NEUTRAL: [
                "{name_placeholder} is doing fine! {observation}. I know there's even more potential waiting to be unlocked!",
                "Steady progress from {name_placeholder}. {observation}. Looking forward to seeing more of that spark!",
            ],
            SentimentLevel.MIXED: [
                "{name_placeholder} has shown some great moments! {positive_note}. With a little focus on {improvement_area}, I know we'll see even better results!",
                "I see the potential in {name_placeholder}! {positive_note}, and working on {improvement_area} will take things to the next level!",
            ],
            SentimentLevel.NEGATIVE: [
                "Hey {name_placeholder}, let's chat about how we can turn things around. {issue}. I believe you can do this!",
                "{name_placeholder}, I want to help you succeed. {issue}. Together we can work through this!",
            ],
            SentimentLevel.SUPER_NEGATIVE: [
                "{name_placeholder}, we need to have a serious conversation. {issue}. I still believe in you, but we need to see changes now.",
                "This is a critical moment for {name_placeholder}. {issue}. Let's work together to make a real turnaround happen.",
            ],
        },
        FeedbackPersona.DIRECT_CRITIC: {
            SentimentLevel.SUPER_POSITIVE: [
                "{name_placeholder} exceeded all targets. {achievement}. Results speak for themselves. Well done.",
                "Excellent execution by {name_placeholder}. {achievement}. This is the standard to maintain.",
            ],
            SentimentLevel.POSITIVE: [
                "{name_placeholder} met objectives. {achievement}. Good work. Continue on this path.",
                "Acceptable performance from {name_placeholder}. {achievement}. Keep it up.",
            ],
            SentimentLevel.NEUTRAL: [
                "{name_placeholder} is performing at baseline. {observation}. Neither exceptional nor problematic.",
                "Standard work from {name_placeholder}. {observation}. Meets minimum requirements.",
            ],
            SentimentLevel.MIXED: [
                "{name_placeholder} shows inconsistency. {positive_note}. But {improvement_area}. Need more reliability.",
                "Mixed results from {name_placeholder}. Some wins: {positive_note}. Some misses: {improvement_area}.",
            ],
            SentimentLevel.NEGATIVE: [
                "{name_placeholder} is underperforming. {issue}. This needs to change.",
                "Below expectations. {issue}. {name_placeholder} must improve or face consequences.",
            ],
            SentimentLevel.SUPER_NEGATIVE: [
                "Unacceptable performance from {name_placeholder}. {issue}. Final warning.",
                "Critical failure. {issue}. {name_placeholder} is on a performance improvement plan effective immediately.",
            ],
        },
        FeedbackPersona.ANALYTICAL_OBSERVER: {
            SentimentLevel.SUPER_POSITIVE: [
                "Analysis of {name_placeholder}'s metrics shows exceptional performance across all KPIs. {achievement}. Data indicates top 5% ranking among peers.",
                "Quantitative review of {name_placeholder}: all targets exceeded by 20%+. {achievement}. Trend analysis projects continued high performance.",
            ],
            SentimentLevel.POSITIVE: [
                "{name_placeholder}'s performance data indicates above-average results. {achievement}. Metrics trending positively quarter-over-quarter.",
                "Review of {name_placeholder}'s KPIs shows solid performance. {achievement}. Year-to-date tracking shows 15% improvement.",
            ],
            SentimentLevel.NEUTRAL: [
                "{name_placeholder}'s metrics are within normal parameters. {observation}. No significant deviation from expected benchmarks.",
                "Data analysis for {name_placeholder} shows median performance. {observation}. Additional data points needed for trend analysis.",
            ],
            SentimentLevel.MIXED: [
                "{name_placeholder}'s performance shows variance. Strong in: {positive_note}. Below threshold in: {improvement_area}. Standard deviation exceeds acceptable range.",
                "Bimodal distribution in {name_placeholder}'s results. {positive_note} correlates with project type. {improvement_area} requires process intervention.",
            ],
            SentimentLevel.NEGATIVE: [
                "{name_placeholder}'s metrics are below acceptable thresholds. {issue}. Gap analysis indicates specific skill deficits.",
                "Quantitative assessment: {name_placeholder} underperforming by 25%. {issue}. Root cause analysis recommended.",
            ],
            SentimentLevel.SUPER_NEGATIVE: [
                "Critical alert: {name_placeholder}'s KPIs in red zone. {issue}. Immediate intervention required per policy.",
                "Data indicates systemic underperformance from {name_placeholder}. {issue}. Metrics warrant escalation to HR.",
            ],
        },
        FeedbackPersona.SUPPORTIVE_COACH: {
            SentimentLevel.SUPER_POSITIVE: [
                "I'm really proud of you, {name_placeholder}. {achievement}. You've shown tremendous growth and I'm here to support your continued success.",
                "{name_placeholder}, your hard work has truly paid off. {achievement}. Let's celebrate this achievement and plan for what's next together.",
            ],
            SentimentLevel.POSITIVE: [
                "You're doing great work, {name_placeholder}. {achievement}. I'm here to help you keep building on this momentum.",
                "Nice progress, {name_placeholder}! {achievement}. Let's keep working together to reach even higher.",
            ],
            SentimentLevel.NEUTRAL: [
                "{name_placeholder}, let's talk about where you are and where you want to go. {observation}. I'm confident we can chart a path forward together.",
                "I see steady effort from you, {name_placeholder}. {observation}. Let's identify some goals that will energize you.",
            ],
            SentimentLevel.MIXED: [
                "{name_placeholder}, I see your strengths clearly: {positive_note}. I also want to help you work on {improvement_area}. We'll tackle this together.",
                "You have real potential, {name_placeholder}. {positive_note}. Let's create a plan to address {improvement_area} - I'm here to help.",
            ],
            SentimentLevel.NEGATIVE: [
                "{name_placeholder}, I'm concerned and I want to help. {issue}. Let's work through this together and find solutions.",
                "We need to talk, {name_placeholder}. {issue}. I believe in you and want to support you through this challenge.",
            ],
            SentimentLevel.SUPER_NEGATIVE: [
                "{name_placeholder}, this is a serious situation, but I'm not giving up on you. {issue}. Let's put together an intensive plan to turn this around.",
                "I have to be honest with you, {name_placeholder}. {issue}. This is your chance to make real changes, and I'll be here to support you every step of the way.",
            ],
        },
        FeedbackPersona.PRAGMATIC_ADVISOR: {
            SentimentLevel.SUPER_POSITIVE: [
                "{name_placeholder} delivered exactly what was needed, and then some. {achievement}. Practical approach led to excellent results.",
                "Strong practical execution from {name_placeholder}. {achievement}. The approach was efficient and effective.",
            ],
            SentimentLevel.POSITIVE: [
                "{name_placeholder} gets the job done. {achievement}. Reliable and practical approach to work.",
                "Solid, dependable work from {name_placeholder}. {achievement}. No complaints here.",
            ],
            SentimentLevel.NEUTRAL: [
                "{name_placeholder} is handling responsibilities adequately. {observation}. Nothing urgent to address.",
                "Standard performance from {name_placeholder}. {observation}. Keeping things running smoothly.",
            ],
            SentimentLevel.MIXED: [
                "{name_placeholder} does well in some areas. {positive_note}. But practically speaking, {improvement_area} needs work.",
                "The reality is {name_placeholder} has ups and downs. Good: {positive_note}. Needs attention: {improvement_area}.",
            ],
            SentimentLevel.NEGATIVE: [
                "Let's be practical, {name_placeholder}. {issue}. Here's what needs to change and how.",
                "Bottom line: {name_placeholder}'s work isn't meeting needs. {issue}. Let's fix this.",
            ],
            SentimentLevel.SUPER_NEGATIVE: [
                "I'll be direct, {name_placeholder}. {issue}. The situation is serious and requires immediate action.",
                "{name_placeholder}, we need to address this head-on. {issue}. Time for a concrete turnaround plan.",
            ],
        },
    }

    # Placeholder content
    ACHIEVEMENTS = [
        "Completed the Q4 project two weeks ahead of schedule with outstanding quality",
        "Successfully led the cross-functional initiative resulting in 30% efficiency gains",
        "Received excellent feedback from stakeholders on the client presentation",
        "Demonstrated exceptional problem-solving skills in resolving the critical issue",
        "Mentored three junior team members who all received positive reviews",
        "Delivered comprehensive documentation that became the team standard",
        "Proactively identified and addressed potential risks before they became problems",
        "Consistently met all deadlines while maintaining high quality standards",
    ]

    OBSERVATIONS = [
        "Tasks are completed on time and meet basic requirements",
        "Collaboration with team members is professional and appropriate",
        "Technical skills are being applied effectively to assigned work",
        "Communication is clear and timely in most situations",
        "Work output is consistent with role expectations",
    ]

    POSITIVE_NOTES = [
        "technical execution has been strong",
        "communication with the team has been excellent",
        "problem-solving abilities have been evident",
        "dedication to quality is apparent",
        "project management skills are developing well",
    ]

    IMPROVEMENT_AREAS = [
        "meeting attendance and punctuality need attention",
        "documentation could be more thorough",
        "stakeholder communication requires more consistency",
        "attention to detail on deliverables should improve",
        "time management skills need development",
    ]

    ISSUES = [
        "Multiple deadlines were missed without prior communication",
        "Quality of recent deliverables has declined significantly",
        "Team collaboration has been challenging based on peer feedback",
        "Key responsibilities have been neglected",
        "Performance metrics are consistently below target",
    ]

    def __init__(self, privacy: PrivacyProfile):
        self.privacy = privacy
        self.use_personas = privacy.feedback_personas

    def generate(
        self,
        sentiment: SentimentLevel,
        target_length: int = 200,
        keywords: Optional[List[str]] = None,
        persona: Optional[FeedbackPersona] = None
    ) -> str:
        """
        Generate synthetic feedback text.

        Args:
            sentiment: Desired sentiment level
            target_length: Approximate target length
            keywords: Optional topic keywords to include
            persona: Specific persona (random if None)

        Returns:
            Generated feedback text
        """
        # Select persona
        if persona is None and self.use_personas:
            persona = random.choice(list(FeedbackPersona))
        elif persona is None:
            persona = FeedbackPersona.PRAGMATIC_ADVISOR

        # Get templates for this persona/sentiment
        templates = self.TEMPLATES.get(persona, {}).get(sentiment, [])
        if not templates:
            templates = self.TEMPLATES[FeedbackPersona.PRAGMATIC_ADVISOR][sentiment]

        # Select and fill template
        template = random.choice(templates)

        # Replace placeholders
        text = template.format(
            name_placeholder="[Employee]",
            achievement=random.choice(self.ACHIEVEMENTS),
            observation=random.choice(self.OBSERVATIONS),
            positive_note=random.choice(self.POSITIVE_NOTES),
            improvement_area=random.choice(self.IMPROVEMENT_AREAS),
            issue=random.choice(self.ISSUES),
        )

        # Optionally incorporate keywords (without memorization)
        if keywords and random.random() > 0.5:
            keyword = random.choice(keywords[:10])
            text = text.replace("work", f"work on {keyword}", 1)

        return text

    def generate_edge_case(self, case_type: str) -> str:
        """Generate anomalous feedback for edge case testing"""
        edge_cases = {
            "toxic_positivity": (
                "Everything is absolutely perfect! [Employee] is amazing in every way "
                "and has no areas for improvement whatsoever. The best performer ever! "
                "I'm SO thrilled with everything! Cannot possibly be better!"
            ),
            "burnout_signals": (
                "Excellent results from [Employee], but I've noticed some concerning "
                "patterns. The late-night emails and weekend work have been impressive, "
                "though the last few weeks showed signs of fatigue. Perhaps we should "
                "discuss workload balance."
            ),
            "passive_aggressive": (
                "[Employee] certainly has a unique approach to collaboration. While the "
                "work eventually gets done, it would be nice if deadlines were considered "
                "more of a commitment than a suggestion. But sure, everything is fine."
            ),
            "bias_signal": (
                "[Employee] would benefit from being more assertive in meetings, perhaps "
                "speaking up more like their colleagues. Their technical work is good, "
                "though the presentation style could be more confident."
            ),
            "vague_negative": (
                "There are some concerns about [Employee]'s overall fit with the team "
                "dynamics. While specific examples are difficult to articulate, the "
                "general sense is that improvement is needed in various areas."
            ),
        }

        return edge_cases.get(
            case_type,
            "[Employee]'s performance has been noted. Further discussion required."
        )

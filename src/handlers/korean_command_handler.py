#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Korean Command Handler
Handles all Korean bot commands (!질문, !일정, !기억, etc.)
"""

import re
import logging
from datetime import datetime, timedelta
from typing import Dict, Tuple, Optional
import json

logger = logging.getLogger(__name__)


class KoreanCommandHandler:
    """Handler for Korean bot commands"""

    def __init__(self, db, gemini_handler):
        """Initialize with database and Gemini handler"""
        self.db = db
        self.gemini = gemini_handler

        # Command patterns (order matters - longer commands first!)
        self.commands = {
            '!질문': self.handle_question,
            '!검색': self.handle_web_search,
            '!일정확인': self.handle_schedule_check,
            '!일정': self.handle_schedule,
            '!기억': self.handle_memory,
            '!요약': self.handle_summary,
            '!추천': self.handle_recommendation,
            '!반복': self.handle_recurring,
            '!출장저장': self.handle_trip_save,
            '!출장등록': self.handle_trip_register,
        }

        logger.info("Korean Command Handler initialized")

    def parse_command(self, message: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Parse Korean command from message
        Returns: (command, content) or (None, None) if no command found
        """
        message = message.strip()

        for cmd in self.commands.keys():
            if message.startswith(cmd):
                content = message[len(cmd):].strip()
                return cmd, content

        return None, None

    def handle_command(self, user_id: str, message: str) -> Tuple[str, int, int]:
        """
        Handle a Korean command
        Returns: (response_text, input_tokens, output_tokens)
        """
        cmd, content = self.parse_command(message)

        if cmd is None:
            return None, 0, 0

        logger.info(f"Handling command {cmd} for user {user_id}")

        # Log activity for recommendations
        self.db.log_activity(user_id, f'command_{cmd}', {'content': content[:100]})

        # Call appropriate handler
        handler = self.commands.get(cmd)
        if handler:
            return handler(user_id, content)

        return "알 수 없는 명령어입니다.", 0, 0

    def handle_question(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !질문 command - AI questions with memory context and conversation history
        """
        if not content:
            return "질문 내용을 입력해주세요.\n예: !질문 Python에서 비동기 프로그래밍이란?", 0, 0

        # Get recent 5 conversations for context
        recent_conversations = self.db.get_recent_conversations(user_id, limit=5)
        # Reverse to show oldest first (chronological order)
        recent_conversations.reverse()

        # Get ALL recent memories (not just keyword-based)
        all_memories = self.db.search_memories(user_id, limit=20)

        # Extract keywords from question for filtering
        question_lower = content.lower()
        # Common words to filter out
        stop_words = ['이란', '무엇', '어떻게', '어디서', '언제', '누가', '뭐가', '뭐야', '내가',
                      '나의', '우리', '저의', '제가', '그게', '그거', '있어', '있나', '있을까',
                      '해줘', '알려줘', '말해줘', '설명해', '가르쳐']

        # Extract meaningful keywords (2+ chars, not stop words)
        keywords = []
        for word in content.split():
            if len(word) >= 2 and word not in stop_words:
                keywords.append(word.lower())

        # Score memories based on relevance
        scored_memories = []
        for mem in all_memories:
            score = 0
            mem_text = (mem['title'] + ' ' + mem['content']).lower()

            # Check for keyword matches
            for keyword in keywords:
                if keyword in mem_text:
                    score += 2
                # Also check for partial matches (for Korean conjugations)
                for word in mem_text.split():
                    if keyword[:2] in word or word[:2] in keyword:
                        score += 1

            if score > 0:
                scored_memories.append((score, mem))

        # Sort by score and take top 3
        scored_memories.sort(reverse=True, key=lambda x: x[0])
        relevant_memories = [mem for score, mem in scored_memories[:3]]

        # Build context
        context_parts = []

        # Add conversation history first
        if recent_conversations:
            context_parts.append("=== 최근 대화 내역 ===\n")
            for conv in recent_conversations:
                user_msg = conv['user_message']
                bot_resp = conv['bot_response']
                # Truncate long responses for context
                if len(bot_resp) > 200:
                    bot_resp = bot_resp[:200] + "..."
                context_parts.append(f"사용자: {user_msg}\n")
                context_parts.append(f"봇: {bot_resp}\n\n")

        # Add saved memories
        if relevant_memories:
            context_parts.append("=== 사용자 정보 ===\n")
            context_parts.append("다음은 사용자가 이전에 저장한 정보입니다:\n\n")
            for mem in relevant_memories:
                context_parts.append(f"• {mem['content']}\n")
            context_parts.append("\n")

        # Add instructions
        if context_parts:
            context_parts.append("=== 지시사항 ===\n")
            context_parts.append("위의 '최근 대화 내역'과 '사용자 정보'를 바탕으로 다음 질문에 답변하세요.\n\n")
        else:
            context_parts.append("=== 지시사항 ===\n")

        context_parts.append("중요한 규칙:\n")
        context_parts.append("1. 기본적으로 한국어로 답변하세요.\n")
        context_parts.append("2. 사용자가 번역을 요청하면, 요청한 언어로 번역하세요 (영어, 스페인어, 프랑스어 등).\n")
        context_parts.append("3. '방금 말한거', '이거', '그거', '아까' 등의 표현이 나오면 최근 대화 내역을 참조하세요.\n")
        context_parts.append("4. 번역 요청 시 '최근 대화 내역'의 마지막 발언을 번역 대상으로 사용하세요.\n")
        context_parts.append("5. 사용자가 자신에 대해 물어보는 경우, '사용자 정보'를 적극 활용하세요.\n")
        context_parts.append("6. **중요**: 인터넷 검색이나 실시간 정보를 제공할 수 없습니다. '검색해볼게요', '찾아볼게요' 같은 표현을 사용하지 마세요. 대신 알고 있는 정보를 바탕으로 답변하거나, 최신 정보가 필요하면 '!검색 명령어를 사용해보세요'라고 안내하세요.\n\n")
        context_parts.append(f"현재 질문: {content}\n")

        # Combine context with question
        full_prompt = "".join(context_parts)

        # Use Gemini to answer with context
        response_text, output_tokens = self.gemini.get_response(full_prompt)
        input_tokens = len(full_prompt.split())  # Simple approximation

        # Add footer showing context used
        context_info = []
        if recent_conversations:
            context_info.append(f"대화 {len(recent_conversations)}개")
        if relevant_memories:
            context_info.append(f"기억 {len(relevant_memories)}개")

        if context_info:
            response_text += f"\n\n💡 {', '.join(context_info)}를 참고했습니다."

        return response_text, input_tokens, output_tokens

    def handle_web_search(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !검색 command - Web search with AI summary
        """
        if not content:
            return """🔍 웹 검색 사용법:

!검색 <검색어>

예시:
!검색 Unipass 장애 뉴스
!검색 Python 비동기 프로그래밍

검색된 정보를 AI가 요약해서 알려드립니다.""", 0, 0

        try:
            # Get user's search preferences from memories
            memories = self.db.search_memories(user_id, keyword="검색", limit=5)
            search_preferences = []
            for mem in memories:
                mem_text = mem['content'].lower()
                if '네이버' in mem_text or '구글' in mem_text or '검색' in mem_text:
                    search_preferences.append(mem['content'])

            # Build search context
            search_context = ""
            if search_preferences:
                search_context = "사용자 검색 선호사항:\n" + "\n".join([f"- {pref}" for pref in search_preferences]) + "\n\n"

            # Perform web search using Gemini with instructions
            search_prompt = f"""{search_context}다음 주제에 대해 검색하고 정보를 제공해주세요:
"{content}"

중요: 인터넷에 접속할 수 없다면, 알고 있는 일반적인 정보를 바탕으로 답변하되, 최신 뉴스나 실시간 정보는 제공할 수 없음을 명확히 밝혀주세요.

답변 형식:
1. **주제 설명**: 무엇인지 간단히 설명
2. **주요 정보**: 알고 있는 핵심 내용
3. **참고사항**: 최신 정보가 필요한 경우 어디서 찾을 수 있는지

간결하고 명확하게 답변해주세요."""

            response_text, output_tokens = self.gemini.get_response(search_prompt)
            input_tokens = len(search_prompt.split())

            # Add disclaimer
            response_text += "\n\n💡 이 정보는 AI 지식 기반이며, 최신 정보는 네이버/구글에서 직접 확인해주세요."

            return response_text, input_tokens, output_tokens

        except Exception as e:
            logger.error(f"Error in web search: {e}")
            return f"검색 중 오류가 발생했습니다: {str(e)}", 10, 10

    def handle_schedule(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !일정 command - Schedule with automatic notifications
        Uses AI to parse natural language schedule input
        """
        if not content:
            schedules = self.db.get_upcoming_schedules(user_id, limit=5)
            if not schedules:
                return """📅 등록된 일정이 없습니다.

일정을 등록하려면:
!일정 내일 오후 3시 팀 미팅
!일정 2025-12-01 10:00 프로젝트 마감
!일정 다음주 월요일 9시 클라이언트 미팅""", 0, 0

            # Format schedule list
            lines = ["📅 다가오는 일정:\n"]
            for idx, sched in enumerate(schedules, 1):
                schedule_time = sched['schedule_time']
                title = sched['title']
                lines.append(f"{idx}. {schedule_time} - {title}")

            return "\n".join(lines), 0, 0

        # Use AI to parse schedule
        parse_prompt = f"""다음 일정 정보를 파싱해주세요:
"{content}"

JSON 형식으로 응답해주세요:
{{
    "title": "일정 제목",
    "description": "상세 설명 (선택)",
    "schedule_time": "YYYY-MM-DD HH:MM:SS",
    "notification_minutes_before": 30
}}

현재 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        ai_response, _ = self.gemini.get_response(parse_prompt)

        try:
            # Extract JSON from AI response
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                parsed = json.loads(json_match.group())

                # Calculate notification time
                schedule_time = datetime.strptime(parsed['schedule_time'], '%Y-%m-%d %H:%M:%S')
                notification_time = schedule_time - timedelta(minutes=parsed.get('notification_minutes_before', 30))

                # Add to database
                schedule_id = self.db.add_schedule(
                    user_id=user_id,
                    title=parsed['title'],
                    description=parsed.get('description', ''),
                    schedule_time=schedule_time,
                    notification_time=notification_time
                )

                if schedule_id:
                    return f"""✅ 일정이 등록되었습니다!

📌 {parsed['title']}
🕐 {schedule_time.strftime('%Y년 %m월 %d일 %H:%M')}
🔔 {notification_time.strftime('%H:%M')}에 알림 예정""", 50, 100
                else:
                    return "일정 저장에 실패했습니다.", 50, 50
            else:
                return "일정 파싱에 실패했습니다. 다시 시도해주세요.\n예: !일정 내일 오후 3시 팀 미팅", 50, 50

        except Exception as e:
            logger.error(f"Error parsing schedule: {e}")
            return f"일정 처리 중 오류가 발생했습니다: {str(e)}", 50, 50

    def handle_schedule_check(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !일정확인 command - Show today's schedules
        """
        today_schedules = self.db.get_today_schedules(user_id)

        if not today_schedules:
            return f"""📅 오늘 등록된 일정이 없습니다.

오늘 날짜: {datetime.now().strftime('%Y년 %m월 %d일 (%A)')}

일정을 등록하려면:
!일정 오늘 오후 3시 팀 미팅""", 0, 0

        # Format today's schedules
        now = datetime.now()
        today_str = now.strftime('%Y년 %m월 %d일 (%A)')
        lines = [f"📅 오늘의 일정 ({today_str})\n"]

        completed_count = 0
        upcoming_count = 0
        past_count = 0

        for idx, sched in enumerate(today_schedules, 1):
            schedule_time_str = sched['schedule_time']
            # Parse schedule time
            schedule_time = datetime.strptime(schedule_time_str, '%Y-%m-%d %H:%M:%S')

            # Extract time from schedule_time (YYYY-MM-DD HH:MM:SS)
            time_str = schedule_time_str[11:16] if len(schedule_time_str) >= 16 else schedule_time_str
            title = sched['title']
            is_completed = sched['is_completed']
            is_notified = sched['is_notified']
            description = sched.get('description', '')

            # Status indicators
            if is_completed:
                status = "✅"
                completed_count += 1
            elif schedule_time < now:
                # Past schedule that hasn't been marked as completed
                status = "⏹️"
                past_count += 1
            elif is_notified:
                status = "🔔"
                upcoming_count += 1
            else:
                status = "⏰"
                upcoming_count += 1

            # Build line
            line = f"{idx}. {status} {time_str} - {title}"
            if description:
                line += f"\n   📝 {description}"

            lines.append(line)

        # Add summary
        lines.append(f"\n━━━━━━━━━━━━━━━")
        total = len(today_schedules)

        if past_count > 0:
            lines.append(f"총 {total}개 일정 (완료: {completed_count}, 지남: {past_count}, 예정: {upcoming_count})")
        else:
            lines.append(f"총 {total}개 일정 (완료: {completed_count}, 예정: {upcoming_count})")

        # Add legend
        lines.append(f"\n✅ 완료  ⏹️ 지남  🔔 알림완료  ⏰ 예정")

        return "\n".join(lines), 0, 0

    def handle_memory(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !기억 command - Personal work database
        """
        if not content:
            # Show recent memories
            memories = self.db.search_memories(user_id, limit=5)
            if not memories:
                return """🧠 저장된 기억이 없습니다.

새로운 내용을 기억하려면:
!기억 [제목] 프로젝트 X API 엔드포인트는 /api/v1/users
!기억 [회의록] 2025-11-25 팀 회의 - 새로운 기능 추가 결정

검색하려면:
!기억 검색: 프로젝트""", 0, 0

            lines = ["🧠 최근 기억:\n"]
            for idx, mem in enumerate(memories, 1):
                title = mem['title']
                content_preview = mem['content'][:50] + '...' if len(mem['content']) > 50 else mem['content']
                created = mem['created_at'][:10]
                lines.append(f"{idx}. [{title}] {content_preview} ({created})")

            return "\n".join(lines), 0, 0

        # Check if it's a search query
        if content.startswith('검색:') or content.startswith('찾기:'):
            keyword = content.split(':', 1)[1].strip()
            memories = self.db.search_memories(user_id, keyword=keyword, limit=10)

            if not memories:
                return f"'{keyword}'에 대한 기억을 찾을 수 없습니다.", 0, 0

            lines = [f"🔍 '{keyword}' 검색 결과:\n"]
            for idx, mem in enumerate(memories, 1):
                title = mem['title']
                content_preview = mem['content'][:80]
                lines.append(f"{idx}. [{title}]\n   {content_preview}\n")

            return "\n".join(lines), 0, 0

        # Parse and store new memory using AI
        parse_prompt = f"""다음 내용을 분석하여 제목과 본문을 추출해주세요:
"{content}"

JSON 형식으로 응답:
{{
    "title": "짧은 제목 (10자 이내)",
    "content": "전체 내용",
    "tags": "관련 태그들 (쉼표로 구분)",
    "category": "카테고리 (예: 업무, 개발, 회의, 메모)"
}}
"""

        ai_response, _ = self.gemini.get_response(parse_prompt)

        try:
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                parsed = json.loads(json_match.group())

                memory_id = self.db.add_memory(
                    user_id=user_id,
                    title=parsed['title'],
                    content=parsed['content'],
                    tags=parsed.get('tags', ''),
                    category=parsed.get('category', '메모')
                )

                if memory_id:
                    return f"""✅ 기억했습니다!

📝 [{parsed['title']}]
📂 {parsed.get('category', '메모')}
🏷️  {parsed.get('tags', '')}""", 50, 100
                else:
                    return "기억 저장에 실패했습니다.", 50, 50
            else:
                # Fallback: save as-is
                memory_id = self.db.add_memory(
                    user_id=user_id,
                    title=content[:30],
                    content=content,
                    category='메모'
                )
                if memory_id:
                    return f"✅ 기억했습니다!\n\n{content[:100]}", 20, 20
                else:
                    return "기억 저장에 실패했습니다.", 10, 10

        except Exception as e:
            logger.error(f"Error storing memory: {e}")
            return f"기억 처리 중 오류가 발생했습니다: {str(e)}", 50, 50

    def handle_summary(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !요약 command - Concise summarization (under 50% of original length)
        """
        if not content:
            return """📋 긴 문서를 간결하게 요약합니다.

사용법:
!요약 [긴 텍스트나 문서 내용]

예시:
!요약 오늘 회의에서는 새로운 프로젝트에 대해 논의했습니다.
     팀장님은 3주 내에 프로토타입을 완성해야 한다고 강조했고...
""", 0, 0

        # Calculate target length (50% of original)
        original_length = len(content)
        target_length = original_length // 2

        # Use AI to create concise summary
        summary_prompt = f"""다음 내용을 **매우 간결하게** 요약해주세요.

원문 ({original_length}자):
{content}

[중요 지시사항]
1. 요약은 반드시 원문의 50% 이하 길이({target_length}자 이하)로 작성하세요.
2. 핵심 내용만 포함하고, 부가 설명은 제거하세요.
3. 간단한 bullet point 형식으로 작성하세요.
4. 불필요한 말은 모두 제거하고 핵심만 남기세요.

요약:
"""

        summary, output_tokens = self.gemini.get_response(summary_prompt)
        input_tokens = len(content.split())

        # Add length info
        summary_length = len(summary)
        compression_ratio = (summary_length / original_length * 100) if original_length > 0 else 0
        summary += f"\n\n📊 원문: {original_length}자 → 요약: {summary_length}자 ({compression_ratio:.1f}%)"

        return summary, input_tokens, output_tokens

    def handle_recommendation(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !추천 command - Personalized recommendations based on patterns
        """
        # Get user activity patterns
        patterns = self.db.get_user_activity_patterns(user_id, days=30)
        recent_schedules = self.db.get_upcoming_schedules(user_id, limit=3)
        recent_memories = self.db.search_memories(user_id, limit=5)

        # Build context for AI
        context = f"""사용자 활동 패턴 분석:

최근 30일 활동:
{json.dumps(patterns, ensure_ascii=False, indent=2)}

다가오는 일정: {len(recent_schedules)}개
저장된 기억: {len(recent_memories)}개

이 사용자에게 맞춤형 추천을 제공해주세요:
1. 업무 효율을 높일 수 있는 방법
2. 자주 사용하는 기능 기반 팁
3. 놓치기 쉬운 중요한 작업 알림
"""

        recommendations, output_tokens = self.gemini.get_response(context)

        result = f"""💡 맞춤 추천

{recommendations}

---
💬 더 자세한 추천을 원하시면 구체적인 질문을 해주세요!
"""

        return result, 100, output_tokens

    def handle_recurring(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !반복 command - Recurring task notifications
        """
        if not content:
            return """🔁 반복 작업 관리

사용법:
!반복 매일 09:00 일일 스탠드업 미팅
!반복 매주 월요일 10:00 주간 보고서 작성
!반복 매월 1일 월간 결산

지원 주기:
- 매일, 매주 [요일], 매월 [일]
""", 0, 0

        # Parse recurring task using AI
        parse_prompt = f"""다음 반복 작업을 파싱해주세요:
"{content}"

JSON 형식으로 응답:
{{
    "title": "작업 제목",
    "description": "상세 설명",
    "frequency": "daily|weekly|monthly",
    "frequency_detail": "월요일|1일|매일 등",
    "time": "HH:MM",
    "next_run": "YYYY-MM-DD HH:MM:SS"
}}

현재 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        ai_response, _ = self.gemini.get_response(parse_prompt)

        try:
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                parsed = json.loads(json_match.group())

                task_id = self.db.add_recurring_task(
                    user_id=user_id,
                    title=parsed['title'],
                    description=parsed.get('description', ''),
                    frequency=f"{parsed['frequency']}:{parsed.get('frequency_detail', '')}",
                    next_run=parsed['next_run']
                )

                if task_id:
                    return f"""✅ 반복 작업이 등록되었습니다!

🔁 {parsed['title']}
⏰ {parsed['frequency_detail']} {parsed['time']}
📅 다음 실행: {parsed['next_run'][:16]}""", 50, 100
                else:
                    return "반복 작업 저장에 실패했습니다.", 50, 50
            else:
                return "반복 작업 파싱에 실패했습니다.", 50, 50

        except Exception as e:
            logger.error(f"Error parsing recurring task: {e}")
            return f"반복 작업 처리 중 오류: {str(e)}", 50, 50

    def handle_trip_save(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !출장저장 command - Automatic business trip plan creation
        """
        if not content:
            return """✈️  출장 계획 자동 생성

사용법:
!출장저장 서울 본사 미팅, 12월 5-7일, 예산 100만원

AI가 자동으로:
- 출장 일정 분석
- 필요 준비물 체크리스트
- 예산 계획 제안
""", 0, 0

        # Use AI to create trip plan
        plan_prompt = f"""다음 출장 정보로 상세한 계획을 생성해주세요:
"{content}"

다음 형식으로 작성:

## 출장 개요
- 목적지:
- 목적:
- 기간:
- 예산:

## 준비 체크리스트
- [ ] 항목 1
- [ ] 항목 2
...

## 일정 계획
Day 1:
Day 2:
...

## 예산 계획
- 교통비:
- 숙박비:
- 식비:
...

JSON 데이터도 함께 제공:
{{
    "destination": "목적지",
    "purpose": "목적",
    "start_date": "YYYY-MM-DD",
    "end_date": "YYYY-MM-DD",
    "budget": 숫자
}}
"""

        plan, output_tokens = self.gemini.get_response(plan_prompt)

        # Try to extract JSON and save to database
        try:
            json_match = re.search(r'\{[\s\S]*\}', plan)
            if json_match:
                parsed = json.loads(json_match.group())

                trip_id = self.db.add_business_trip(
                    user_id=user_id,
                    destination=parsed['destination'],
                    purpose=parsed['purpose'],
                    start_date=parsed['start_date'],
                    end_date=parsed['end_date'],
                    budget=parsed.get('budget'),
                    notes=plan
                )

                if trip_id:
                    plan += f"\n\n✅ 출장 정보가 저장되었습니다 (ID: {trip_id})"
        except:
            pass  # Continue even if JSON parsing fails

        input_tokens = len(content.split())
        return plan, input_tokens, output_tokens

    def handle_trip_register(self, user_id: str, content: str) -> Tuple[str, int, int]:
        """
        Handle !출장등록 command - Business trip registration
        """
        if not content:
            # Show recent trips
            trips = self.db.get_business_trips(user_id, limit=5)
            if not trips:
                return """✈️  등록된 출장이 없습니다.

출장을 등록하려면:
!출장등록 부산, 클라이언트 미팅, 12/10-12/12

저장된 계획을 등록하려면:
!출장저장 명령으로 먼저 계획을 생성하세요.""", 0, 0

            lines = ["✈️  최근 출장 목록:\n"]
            for idx, trip in enumerate(trips, 1):
                dest = trip['destination']
                purpose = trip['purpose']
                start = trip['start_date'][:10]
                status = trip['status']
                lines.append(f"{idx}. {dest} - {purpose} ({start}) [{status}]")

            return "\n".join(lines), 0, 0

        # Parse and register trip
        parse_prompt = f"""다음 출장 정보를 파싱해주세요:
"{content}"

JSON으로 응답:
{{
    "destination": "목적지",
    "purpose": "목적",
    "start_date": "YYYY-MM-DD",
    "end_date": "YYYY-MM-DD",
    "budget": 숫자 (선택)
}}

현재 날짜: {datetime.now().strftime('%Y-%m-%d')}
"""

        ai_response, _ = self.gemini.get_response(parse_prompt)

        try:
            json_match = re.search(r'\{[\s\S]*\}', ai_response)
            if json_match:
                parsed = json.loads(json_match.group())

                trip_id = self.db.add_business_trip(
                    user_id=user_id,
                    destination=parsed['destination'],
                    purpose=parsed['purpose'],
                    start_date=parsed['start_date'],
                    end_date=parsed['end_date'],
                    budget=parsed.get('budget')
                )

                if trip_id:
                    return f"""✅ 출장이 등록되었습니다!

✈️  {parsed['destination']}
📋 {parsed['purpose']}
📅 {parsed['start_date']} ~ {parsed['end_date']}
💰 예산: {parsed.get('budget', '미정')}원

등록번호: {trip_id}""", 50, 100
                else:
                    return "출장 등록에 실패했습니다.", 50, 50
            else:
                return "출장 정보 파싱에 실패했습니다.", 50, 50

        except Exception as e:
            logger.error(f"Error registering trip: {e}")
            return f"출장 등록 중 오류: {str(e)}", 50, 50

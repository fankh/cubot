"""
Stats formatter without token details
"""

def format_user_stats(stats):
    """Format user statistics for display (simplified version)"""
    total_chats = stats.get('total_conversations', 0)
    today_chats = stats.get('today_conversations', 0)
    
    # Format dates nicely
    first_chat = stats.get('first_conversation', 'Never')
    if first_chat and first_chat != 'Never':
        first_chat = first_chat.split('T')[0] if 'T' in first_chat else first_chat[:10]
    
    last_chat = stats.get('last_conversation', 'Never')
    if last_chat and last_chat != 'Never':
        last_chat = last_chat.split('T')[0] if 'T' in last_chat else last_chat[:10]
    
    return f"""📊 Your Usage Summary

Total Conversations: {total_chats}
Today's Chats: {today_chats}
First Chat: {first_chat}
Last Chat: {last_chat}

Thank you for using our service!"""

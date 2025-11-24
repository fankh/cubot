# Add this to your app.py where /stats is handled

elif user_message.lower() == '/stats':
    stats = db.get_user_stats(user_id)
    # Simple stats without token info
    total_chats = stats.get('total_conversations', 0)
    today_chats = stats.get('today_conversations', 0)
    
    response_text = f"""📊 Your Usage Summary

Total Conversations: {total_chats}
Today's Chats: {today_chats}

Type /help for available commands."""
    
    input_tokens = token_counter.count_tokens(user_message)
    output_tokens = token_counter.count_tokens(response_text)

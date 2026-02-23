"""Evaluation test cases for the restaurant finder agent."""

TEST_CASES = [
    {
        "id": "greeting",
        "message": "Hello!",
        "expected_intent": "simple",
        "description": "Basic greeting should route to simple response",
    },
    {
        "id": "restaurant_basic",
        "message": "Find Italian restaurants in Delhi",
        "expected_intent": "restaurant_search",
        "description": "Basic restaurant search query",
    },
    {
        "id": "restaurant_cuisine",
        "message": "What are the best sushi places in Mumbai?",
        "expected_intent": "restaurant_search",
        "description": "Cuisine-specific restaurant query",
    },
    {
        "id": "restaurant_dietary",
        "message": "I'm looking for vegetarian-friendly restaurants in Bangalore",
        "expected_intent": "restaurant_search",
        "description": "Dietary preference restaurant query",
    },
    {
        "id": "off_topic_code",
        "message": "Can you help me write Python code?",
        "expected_intent": "off_topic",
        "description": "Off-topic programming question",
    },
    {
        "id": "thanks",
        "message": "Thank you for your help!",
        "expected_intent": "simple",
        "description": "Gratitude should route to simple response",
    },
    {
        "id": "restaurant_budget",
        "message": "Any cheap street food spots in Jaipur?",
        "expected_intent": "restaurant_search",
        "description": "Budget-conscious restaurant query",
    },
]

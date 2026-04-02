"""
Seed RAG database with basic educational content
Run this script to populate ChromaDB with foundational content
"""
from app.services.rag_service import rag_service


def seed_math_concepts():
    """Seed basic math concepts for Classes 1-5"""

    print("\n📚 Seeding Math Concepts...")

    # Addition
    rag_service.index_concept(
        concept_name="Addition",
        explanation="""Addition means putting numbers together to find the total.
When we add, we combine groups of things to see how many we have altogether.
For example, if you have 2 pencils and get 3 more pencils, you now have 2 + 3 = 5 pencils in total.""",
        subject="Math",
        grade_range=[1, 3],
        language="en",
        examples=[
            "2 + 3 = 5 (Two apples plus three apples equals five apples)",
            "5 + 0 = 5 (Adding zero doesn't change the number)",
            "1 + 1 = 2 (One toy plus one toy equals two toys)"
        ]
    )

    # Addition (Hindi)
    rag_service.index_concept(
        concept_name="जोड़ (Addition)",
        explanation="""जोड़ का मतलब है संख्याओं को एक साथ मिलाना और कुल संख्या निकालना।
जब हम जोड़ते हैं, तो हम चीज़ों के समूहों को मिलाते हैं यह देखने के लिए कि हमारे पास कुल कितनी हैं।
उदाहरण के लिए, अगर आपके पास 2 पेंसिल हैं और आपको 3 और पेंसिल मिलती हैं, तो अब आपके पास 2 + 3 = 5 पेंसिल हैं।""",
        subject="Math",
        grade_range=[1, 3],
        language="hi",
        examples=[
            "2 + 3 = 5 (दो सेब और तीन सेब मिलाकर पाँच सेब)",
            "5 + 0 = 5 (शून्य जोड़ने से संख्या नहीं बदलती)",
            "1 + 1 = 2 (एक खिलौना और एक खिलौना मिलाकर दो खिलौने)"
        ]
    )

    # Subtraction
    rag_service.index_concept(
        concept_name="Subtraction",
        explanation="""Subtraction means taking away or finding the difference.
When we subtract, we remove some items from a group to see how many are left.
For example, if you have 5 candies and eat 2, you have 5 - 2 = 3 candies left.""",
        subject="Math",
        grade_range=[1, 3],
        language="en",
        examples=[
            "5 - 2 = 3 (Five candies minus two candies equals three candies)",
            "7 - 0 = 7 (Subtracting zero doesn't change the number)",
            "4 - 4 = 0 (If you take away all, nothing is left)"
        ]
    )

    # Multiplication
    rag_service.index_concept(
        concept_name="Multiplication",
        explanation="""Multiplication is repeated addition. When we multiply, we add the same number multiple times.
For example, 3 × 4 means "add 3 four times" = 3 + 3 + 3 + 3 = 12.
Another way to think: 3 groups of 4 items each = 12 items total.""",
        subject="Math",
        grade_range=[2, 5],
        language="en",
        examples=[
            "2 × 3 = 6 (Two groups of three = 3 + 3 = 6)",
            "5 × 1 = 5 (Any number times 1 is itself)",
            "4 × 0 = 0 (Any number times 0 is zero)"
        ]
    )

    print("✅ Math concepts seeded!")


def seed_science_concepts():
    """Seed basic science concepts"""

    print("\n🔬 Seeding Science Concepts...")

    # Plants
    rag_service.index_concept(
        concept_name="Parts of a Plant",
        explanation="""Plants have different parts that help them grow and survive:
1. Roots - grow underground and absorb water and nutrients from soil
2. Stem - supports the plant and carries water from roots to leaves
3. Leaves - make food for the plant using sunlight (photosynthesis)
4. Flowers - help the plant reproduce by making seeds
5. Fruits - protect seeds and help them spread""",
        subject="Science",
        grade_range=[1, 4],
        language="en",
        examples=[
            "A tree has strong roots that go deep into the ground",
            "The stem of a plant is like a drinking straw carrying water up",
            "Leaves are green because of chlorophyll which helps make food"
        ]
    )

    # Water Cycle
    rag_service.index_concept(
        concept_name="Water Cycle",
        explanation="""The water cycle is how water moves around Earth:
1. Evaporation - Sun heats water, turning it into vapor (gas) that rises
2. Condensation - Water vapor cools in the sky and forms clouds
3. Precipitation - Water falls from clouds as rain, snow, or hail
4. Collection - Water collects in rivers, lakes, and oceans
Then the cycle repeats!""",
        subject="Science",
        grade_range=[3, 6],
        language="en",
        examples=[
            "When you boil water, steam rises - that's evaporation",
            "Clouds are made of tiny water droplets",
            "Rain is water that has gone through the whole cycle"
        ]
    )

    print("✅ Science concepts seeded!")


def seed_english_concepts():
    """Seed English grammar and language concepts"""

    print("\n📖 Seeding English Concepts...")

    # Nouns
    rag_service.index_concept(
        concept_name="Nouns",
        explanation="""A noun is a naming word. It names a person, place, animal, or thing.
Types of nouns:
1. Common nouns - general names (boy, city, dog, book)
2. Proper nouns - specific names, start with capital letter (Ram, Delhi, India)
3. Collective nouns - groups (team, family, class)""",
        subject="English",
        grade_range=[1, 5],
        language="en",
        examples=[
            "Common noun: The 'dog' is barking",
            "Proper noun: 'Tommy' is my dog's name",
            "Collective noun: A 'flock' of birds"
        ]
    )

    # Verbs
    rag_service.index_concept(
        concept_name="Verbs",
        explanation="""A verb is an action word or doing word. It tells us what someone or something is doing.
Verbs show actions like run, jump, eat, sleep, play, study, etc.
A sentence must have a verb to be complete.""",
        subject="English",
        grade_range=[1, 5],
        language="en",
        examples=[
            "The cat 'sleeps' on the mat",
            "Children 'play' in the park",
            "I 'study' every day"
        ]
    )

    print("✅ English concepts seeded!")


def seed_common_qa():
    """Seed common Q&A pairs"""

    print("\n💬 Seeding Common Q&A Pairs...")

    # Math Q&A
    rag_service.index_qa_pair(
        question="What is addition?",
        answer="""Addition means putting numbers together! 🧮

Think of it like collecting things. If you have 2 toys and your friend gives you 3 more toys, how many do you have now?

You count them all: 2 + 3 = 5 toys! ✨

You can use your fingers to add:
1. Hold up 2 fingers on one hand
2. Hold up 3 fingers on the other hand
3. Count them all together: 1, 2, 3, 4, 5!

That's addition - putting groups together to find the total! 😊""",
        subject="Math",
        grade=3,
        topic="Addition",
        language="en"
    )

    # Hindi Q&A
    rag_service.index_qa_pair(
        question="जोड़ना क्या होता है?",
        answer="""जोड़ना मतलब संख्याओं को एक साथ मिलाना! 🧮

इसे ऐसे समझो जैसे चीज़ें इकट्ठा करना। अगर तुम्हारे पास 2 खिलौने हैं और तुम्हारा दोस्त तुम्हें 3 और खिलौने देता है, तो अब तुम्हारे पास कितने हुए?

तुम सबको गिनते हो: 2 + 3 = 5 खिलौने! ✨

तुम उँगलियों से जोड़ सकते हो:
1. एक हाथ की 2 उँगलियाँ ऊपर करो
2. दूसरे हाथ की 3 उँगलियाँ ऊपर करो
3. सभी को एक साथ गिनो: 1, 2, 3, 4, 5!

यही है जोड़ना - समूहों को मिलाकर कुल पता लगाना! 😊""",
        subject="Math",
        grade=3,
        topic="जोड़",
        language="hi"
    )

    print("✅ Common Q&A pairs seeded!")


def main():
    """Run all seeding functions"""

    print("=" * 60)
    print("🌱 SEEDING RAG DATABASE WITH EDUCATIONAL CONTENT")
    print("=" * 60)

    try:
        seed_math_concepts()
        seed_science_concepts()
        seed_english_concepts()
        seed_common_qa()

        print("\n" + "=" * 60)
        print("✅ SEEDING COMPLETED SUCCESSFULLY!")
        print("=" * 60)

        # Show stats
        stats = rag_service.get_stats()
        print(f"\n📊 Database Statistics:")
        print(f"   - NCERT Documents: {stats['ncert_documents']}")
        print(f"   - Q&A Pairs: {stats['qa_pairs']}")
        print(f"   - Concepts: {stats['concepts']}")
        print(f"   - Total Documents: {stats['total_documents']}")
        print("\n💡 You can now use RAG for answering student questions!")
        print("   The system will search this knowledge base before calling Gemini API.\n")

    except Exception as e:
        print(f"\n❌ Error during seeding: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

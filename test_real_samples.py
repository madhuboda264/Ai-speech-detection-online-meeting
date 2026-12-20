"""
Test with real ChatGPT responses vs actual human interview responses
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from ai_detector_v2 import detect_ai_text, initialize_detector
from grammar_corrector import correct_text

def test_real_samples():
    print("=" * 80)
    print("TESTING WITH REAL SAMPLES")
    print("=" * 80)
    
    initialize_detector()
    print()
    
    # Real ChatGPT responses (copied from actual ChatGPT conversations)
    real_ai_samples = [
        """Machine learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed. It works by using algorithms that iteratively learn from data, allowing computers to find hidden insights and make predictions or decisions based on patterns they discover. The three main types are supervised learning, where models learn from labeled data, unsupervised learning, which finds patterns in unlabeled data, and reinforcement learning, where agents learn through trial and error by receiving rewards or penalties.""",
        """Artificial intelligence, as a conceptual and operational construct, functions through the systematic ingestion, transformation, and probabilistic interpretation of multidimensional data representations in order to generate contextually coherent and statistically optimized outputs. From an abstract perspective, the process involves iterative parameter adjustment, recursive pattern reinforcement, and token-level prediction strategies that collectively approximate semantic intent without possessing intrinsic understanding or consciousness. The resulting text is produced via likelihood maximization across learned distributions, emphasizing fluency, structural symmetry, and informational density in a manner that is explicitly synthetic, algorithmically deterministic, and demonstrably non-human in origin, thereby reflecting the characteristic signatures of machine-generated language that can be readily identified by even low-capacity detection models.""",
        """Artificial intelligence is a part of computer technology where machines try to work like humans. It is mainly used to make systems smart and automatic. AI works by taking data and learning from it again and again. It helps machines to give answers, predictions, or actions based on previous data. Many applications today use artificial intelligence for simple tasks like suggestions, automation, and analysis. Overall, AI is a growing technology and it is used widely in many fields to reduce human effort and improve efficiency.""",
        """To optimize database performance, you should implement several key strategies. First, create appropriate indexes on frequently queried columns to speed up data retrieval. Second, normalize your database schema to reduce redundancy while maintaining necessary relationships. Third, use query optimization techniques such as avoiding SELECT *, using prepared statements, and implementing connection cooling. Additionally, consider partitioning large tables, implementing caching mechanisms, and regularly analyzing query execution plans to identify bottle mix.""",
        """ Artificial intelligence is a technology that allows machines to think and act like humans in a simple way. It works by using data and algorithms to learn patterns and make decisions based on that data. AI is used in many areas like education, healthcare, and mobile applications. It helps in doing tasks faster and with less human effort. Many systems today depend on AI to improve performance and accuracy. Overall, artificial intelligence is becoming more common and useful in daily life, and it continues to grow with time.""",
        """The microservices architecture offers several advantages over monolithic applications. It enables independent deployment and scaling of individual services, allowing teams to work autonomously on different components. This architecture improves fault isolation, as failures in one service don't necessarily bring down the entire system. It also provides flexibility in technology choices, as different services can use different programming languages or frameworks. However, it introduces complexity in terms of distributed system challenges, inter-service communication, and data consistency.""",
        """Machine learning is a part of artificial intelligence where systems learn from data without being clearly programmed for every step. The model is trained using examples and then it tries to give correct output. The more data it gets, the better it performs. Machine learning is used in image recognition, text processing, and recommendation systems. It is a popular approach because it improves accuracy with experience.""",
        """Artificial intelligence is a part of Computer technology we get machines try to work like women sit is mainly used to make system smart and automatic had bugs by taking data and learning from it again, and again it helps machines to give answers predictions or action based on previous data many applications today use Intelligence for simple task like suggestions automation and analysis growing technology, and it is used by in many fields to reduce human effect and improve efficiency"""
    ]
    
    # Actual human interview responses (with filler words, hesitation)
    real_human_samples = [
        """So, um, machine learning is basically, you know, when computers can like learn stuff on their own without someone having to program every single thing. Like, instead of writing rules for everything, you just give it a bunch of data and it figures out the patterns itself. There's different types, uh, supervised where you tell it the answers, and unsupervised where it has to find patterns by itself, and there's also that reinforcement one where it learns by trying stuff and getting feedback.""",
        
        """I am really feeling alone lonely. I just want a person to listen to all my words. I got totally traumatized by that incident i said you first. I am tired of crying I am tired of heart pain sleepless nights I can't able to live with this"""
        
        """Well for database optimization, I usually start with making sure we have the right indexes, because that makes a huge difference in query speed. And then, you know, you want to make sure your queries aren't doing unnecessary stuff like selecting all columns when you only need a few. Oh and connection pooling is really important too, especially when you have lots of concurrent users. I've also found that sometimes denormalizing certain tables can help, even though it goes against the textbook approach, if it makes sense for your specific use case.""",
        
        """Microservices, okay so the main benefit I've seen is that you can deploy things independently, right? Like if one service needs an update, you don't have to redeploy everything. And it's great for scaling because you can scale just the parts that need it. But honestly, it can get pretty complex pretty fast. Like dealing with all the communication between services and making sure data stays consistent across them - that's been challenging in my experience. I think it's worth it for larger applications though."""
    ]
    
    print("REAL ChatGPT RESPONSES:")
    print("=" * 80)
    for i, text in enumerate(real_ai_samples, 1):
        print(f"\n🤖 AI Sample {i}:")
        print(f"{text[:100]}...")
        
        # Apply grammar correction first (like the app does)
        correction_result = correct_text(text, method="auto")
        corrected_text = correction_result['corrected']
        
        if correction_result['changes_made']:
            print(f"✨ Grammar corrected")
        
        result = detect_ai_text(corrected_text)
        print(f"AI: {result['ai_probability']*100:.1f}% | Human: {result['human_probability']*100:.1f}% | Flagged: {'YES ✅' if result['is_ai'] else 'NO ❌'}")
    
    print("\n" + "=" * 80)
    print("REAL HUMAN INTERVIEW RESPONSES:")
    print("=" * 80)
    for i, text in enumerate(real_human_samples, 1):
        print(f"\n👤 Human Sample {i}:")
        print(f"{text[:100]}...")
        
        # Apply grammar correction
        correction_result = correct_text(text, method="auto")
        corrected_text = correction_result['corrected']
        
        if correction_result['changes_made']:
            print(f"✨ Grammar corrected")
        
        result = detect_ai_text(corrected_text)
        print(f"AI: {result['ai_probability']*100:.1f}% | Human: {result['human_probability']*100:.1f}% | Flagged: {'YES ❌' if result['is_ai'] else 'NO ✅'}")
    
    print("\n" + "=" * 80)

if __name__ == "__main__":
    test_real_samples()

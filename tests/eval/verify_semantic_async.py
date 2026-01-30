import asyncio
import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from eval.evaluators.semantic_quality import SemanticQualityEvaluator

async def verify_async_evaluator():
    print("Starting SemanticQualityEvaluator Async Verification...")
    
    evaluator = SemanticQualityEvaluator()
    
    # Test parameters
    query_id = "test_async_query"
    exit_code = 0
    status = "success"
    command_type = "verification"
    output_sample = "The system is functioning correctly with high precision."
    
    print(f"Running evaluate_async for {query_id}...")
    try:
        result = await evaluator.evaluate_async(
            query_id=query_id,
            exit_code=exit_code,
            status=status,
            command_type=command_type,
            output_sample=output_sample
        )
        
        print("\nVerification Result:")
        print(f"Status: {result.get('status')}")
        print(f"Score: {result.get('score')}")
        print(f"Completeness: {result.get('completeness')}")
        print(f"Clarity: {result.get('clarity')}")
        print(f"Reason: {result.get('reason')}")
        
        if result.get('status') in ['pass', 'partial'] and result.get('score') > 0:
            print("\n✅ Async verification successful!")
        else:
            print("\n❌ Async verification failed: Unexpected results.")
            
    except Exception as e:
        print(f"\n❌ Async verification failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(verify_async_evaluator())


import os
import sys
import time
from bot.config import config
from bot.enhanced_engine import EnhancedYouTubeViewBot

# Setup logs
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_features")

def test_campaign():
    logger.info("🚀 Starting Feature Verification Test")
    
    # 1. Configure the requested settings programmatically
    # "Enable Warmup", "Engagement", "Geo Targeting (False)"
    
    # We override the loaded config directly for this test
    config.ENABLE_WARMUP = True
    config.WARMUP_VIDEO_COUNT = 1 # Keep it short for testing
    config.WARMUP_BROWSE_HOME = True
    
    config.ENABLE_ENGAGEMENT = True
    config.ENGAGEMENT_LIKE_CHANCE = 100    # Force like for testing
    config.ENGAGEMENT_SUBSCRIBE_CHANCE = 0 # Skip sub for now
    config.ENGAGEMENT_COMMENT_CHANCE = 0   # Skip comment for now
    
    config.ENABLE_GEO_TARGETING = False
    
    # Target Video
    video_url = "https://www.youtube.com/watch?v=27JacQQ0QwU"
    
    logger.info(f"🎯 Target: {video_url}")
    logger.info(f"⚙️ Settings: Warmup={config.ENABLE_WARMUP}, Engagement={config.ENABLE_ENGAGEMENT}, Geo={config.ENABLE_GEO_TARGETING}")

    # 2. Initialize Bot
    bot = EnhancedYouTubeViewBot()
    
    # 3. Run a single view
    # We use run_enhanced_campaign with 1 view
    logger.info("▶ Running 1 view test...")
    
    results = bot.run_enhanced_campaign(
        video_url=video_url,
        watch_duration=30, # Short duration for test
        num_views=1,
        use_proxy=True,
        headless=True
    )
    
    logger.info("✅ Test Complete")
    logger.info(f"Results: {results}")

if __name__ == "__main__":
    test_campaign()

# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')

from services.ai_service import ai_service

print('Provider:', ai_service.current_provider)
print('Client:', ai_service.client)

result = ai_service.generate_copy('狗打恐龙', '抖音', '轻松幽默')
print('Result:', result)

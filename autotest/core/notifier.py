"""
钉钉通知模块
"""
import time
import hmac
import hashlib
import base64
import urllib.parse
from typing import Optional

import requests
from loguru import logger

from autotest.core.config import DingTalkConfig


class DingTalkNotifier:
    """钉钉通知器"""
    
    def __init__(self, config: DingTalkConfig):
        self.config = config
    
    def _sign(self, timestamp: int, secret: str) -> str:
        """生成签名"""
        string_to_sign = f"{timestamp}\n{secret}"
        hmac_code = hmac.new(
            secret.encode('utf-8'),
            string_to_sign.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        return sign
    
    def _get_webhook_url(self) -> str:
        """获取 webhook URL（带签名）"""
        webhook = self.config.webhook
        
        if self.config.secret:
            timestamp = int(time.time() * 1000)
            sign = self._sign(timestamp, self.config.secret)
            webhook = f"{webhook}&timestamp={timestamp}&sign={sign}"
        
        return webhook
    
    def send_text(self, content: str, at_all: bool = False):
        """发送文本消息"""
        if not self.config.enable or not self.config.webhook:
            logger.warning("DingTalk notification is disabled or webhook not configured")
            return
        
        try:
            data = {
                "msgtype": "text",
                "text": {
                    "content": content
                },
                "at": {
                    "isAtAll": at_all
                }
            }
            
            response = requests.post(
                self._get_webhook_url(),
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10,
                proxies={'http': None, 'https': None}  # 禁用代理，避免代理错误
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    logger.info("DingTalk text message sent successfully")
                else:
                    logger.error(f"DingTalk API error: {result}")
            else:
                logger.error(f"DingTalk HTTP error: {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to send DingTalk message: {e}")
    
    def send_markdown(self, title: str, text: str, at_all: bool = False):
        """发送 Markdown 消息"""
        if not self.config.enable or not self.config.webhook:
            logger.warning("DingTalk notification is disabled or webhook not configured")
            return
        
        try:
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "title": title,
                    "text": text
                },
                "at": {
                    "isAtAll": at_all
                }
            }
            
            response = requests.post(
                self._get_webhook_url(),
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=10,
                proxies={'http': None, 'https': None}  # 禁用代理，避免代理错误
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    logger.info("DingTalk markdown message sent successfully")
                else:
                    logger.error(f"DingTalk API error: {result}")
            else:
                logger.error(f"DingTalk HTTP error: {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to send DingTalk markdown: {e}")
    
    def notify_test_complete(self, project: str, robot_id: str, duration: float,
                            pass_rate: float, total: int, passed: int, failed: int,
                            report_url: str = ""):
        """通知测试完成"""
        title = f"RGV 自动化测试完成 - {robot_id}"
        
        status_emoji = "✅" if pass_rate >= 90 else "⚠️" if pass_rate >= 70 else "❌"
        
        text = f"""### {status_emoji} {title}
        
**项目**: {project}
**车号**: {robot_id}
**执行时长**: {duration:.1f} 秒
**通过率**: {pass_rate:.1f}%
**用例统计**:
- 总计: {total}
- 通过: {passed}
- 失败: {failed}

"""
        
        if report_url:
            text += f"[查看报告]({report_url})\n"
        
        text += f"\n*{time.strftime('%Y-%m-%d %H:%M:%S')}*"
        
        self.send_markdown(title, text)
    
    def notify_test_failure(self, project: str, robot_id: str, case_name: str,
                           error_msg: str, request_info: str = "", response_info: str = ""):
        """通知测试失败"""
        title = f"❌ RGV 测试失败告警 - {robot_id}"
        
        text = f"""### {title}

**项目**: {project}
**车号**: {robot_id}
**失败用例**: {case_name}

**错误信息**:
```
{error_msg[:500]}
```

"""
        
        if request_info:
            text += f"**请求信息**:\n```\n{request_info[:300]}\n```\n\n"
        
        if response_info:
            text += f"**响应信息**:\n```\n{response_info[:300]}\n```\n\n"
        
        text += f"*{time.strftime('%Y-%m-%d %H:%M:%S')}*"
        
        self.send_markdown(title, text, at_all=True)


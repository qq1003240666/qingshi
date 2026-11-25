import base64
from io import BytesIO
from typing import Any, Dict
from urllib.parse import quote

from config import H5_WEB_BASE_URL
from utils.logging_utils import get_logger

logger = get_logger('H5_QRCODE')


def generate_h5_page_qrcode(scene: str, page: str) -> Dict[str, Any]:
    """复用小程序 scene，生成指向同一页面 H5 路由的二维码。"""
    safe_page = str(page or '').strip().lstrip('/')
    safe_scene = str(scene or '').strip()
    h5_share_url = f'{H5_WEB_BASE_URL}/#/{safe_page}?scene={quote(safe_scene, safe="")}'
    try:
        import qrcode
        image = qrcode.make(h5_share_url, box_size=10, border=2)
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        qrcode_base64 = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode('utf-8')}"
        return {
            'success': True,
            'data': {
                'h5_qrcode_base64': qrcode_base64,
                'h5_share_url': h5_share_url,
            },
            'message': 'H5 二维码生成成功',
        }
    except Exception:
        logger.exception('H5 二维码生成失败 | page=%s | scene=%s', safe_page, safe_scene)
        return {'success': False, 'data': {}, 'message': 'H5 二维码生成失败，请检查服务端 qrcode 依赖'}

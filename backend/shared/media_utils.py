def normalize_media_type(content_type: str, file_name: str = '') -> str:
    safe_type = str(content_type or '').strip().lower()
    if safe_type and '/' in safe_type:
        return safe_type
    if safe_type == 'image':
        return 'image/jpeg'
    if safe_type == 'video':
        return 'video/mp4'
    if not file_name:
        return 'application/octet-stream'
    extension = str(file_name).rsplit('.', maxsplit=1)[-1].lower()
    extension_map = {
        'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png',
        'gif': 'image/gif', 'webp': 'image/webp', 'bmp': 'image/bmp', 'svg': 'image/svg+xml',
        'mp4': 'video/mp4', 'mov': 'video/quicktime', 'm4v': 'video/x-m4v', 'webm': 'video/webm',
        'pdf': 'application/pdf',
        'doc': 'application/msword', 'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'xls': 'application/vnd.ms-excel', 'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'txt': 'text/plain',
    }
    return extension_map.get(extension, 'application/octet-stream')

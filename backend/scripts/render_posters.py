"""
将文字合成到海报图片上，生成最终的带文字海报。
使用方法：python backend/scripts/render_posters.py
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
POSTER_DIR = BACKEND_DIR / 'poster'
CONFIG_PATH = POSTER_DIR / 'poster_config.json'

# Windows字体路径（合成完成后将图片部署到服务器即可，无需服务器有字体）
FONT_BOLD_PATH = r'C:\Windows\Fonts\msyhbd.ttc'  # 微软雅黑粗体
FONT_REGULAR_PATH = r'C:\Windows\Fonts\msyh.ttc'  # 微软雅黑常规

# 海报尺寸 1680x2240
W, H = 1680, 2240

# 颜色
TITLE_COLOR = (245, 230, 200)        # #F5E6C8 古风米黄
SUBTITLE_COLOR = (245, 230, 200, 230)
SLOGAN_COLOR = (245, 230, 200, 180)
SHADOW_COLOR = (0, 0, 0, 160)
LINE_COLOR = (245, 230, 200, 150)


def get_font(size, bold=True):
    """获取字体"""
    path = FONT_BOLD_PATH if bold else FONT_REGULAR_PATH
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def draw_text_with_shadow(draw, pos, text, font, fill, shadow_offset=(4, 6), shadow_blur=8):
    """绘制带阴影的文字"""
    x, y = pos
    # 阴影层：先在透明层画模糊阴影
    shadow_layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    shadow_draw.text((x + shadow_offset[0], y + shadow_offset[1]), text, font=font, fill=SHADOW_COLOR)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    # 将阴影合成到原图
    img = draw._image
    img.paste(shadow_layer, (0, 0), shadow_layer)
    # 画主文字
    draw.text((x, y), text, font=font, fill=fill)


def draw_centered_text_with_shadow(draw, y, text, font, fill, shadow_offset=(4, 6), shadow_blur=8):
    """绘制居中带阴影文字"""
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    x = (W - tw) // 2
    draw_text_with_shadow(draw, (x, y), text, font, fill, shadow_offset, shadow_blur)
    return tw


def add_top_gradient(img):
    """添加顶部渐变遮罩，增强文字可读性"""
    gradient = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(gradient)
    for i in range(500):
        alpha = int(110 * (1 - i / 500))
        gdraw.line([(0, i), (W, i)], fill=(0, 0, 0, alpha))
    img.paste(gradient, (0, 0), gradient)


def add_bottom_gradient(img):
    """添加底部渐变遮罩"""
    gradient = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(gradient)
    for i in range(450):
        alpha = int(140 * (1 - i / 450))
        y = H - 1 - i
        gdraw.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    img.paste(gradient, (0, 0), gradient)


def draw_decorative_line(draw, y, width=280, color=LINE_COLOR):
    """绘制装饰分隔线"""
    x1 = (W - width) // 2
    x2 = x1 + width
    # 中间实线
    mid_y = y
    draw.line([(x1 + 40, mid_y), (x2 - 40, mid_y)], fill=color, width=2)
    # 两端菱形装饰点
    for cx in [x1 + 30, x2 - 30]:
        draw.ellipse([(cx - 5, mid_y - 5), (cx + 5, mid_y + 5)], fill=color)


def render_poster(file_name, title, subtitle, slogan):
    """合成单张海报"""
    src_path = POSTER_DIR / file_name
    if not src_path.exists():
        print(f'  [跳过] 文件不存在: {file_name}')
        return False

    print(f'  [合成] {file_name} ...')
    img = Image.open(src_path).convert('RGBA')

    # 添加渐变遮罩
    add_top_gradient(img)
    add_bottom_gradient(img)

    draw = ImageDraw.Draw(img)

    # === 顶部区域 ===
    # 标题 "青史"
    title_font = get_font(220, bold=True)
    title_y = 180
    draw_centered_text_with_shadow(draw, title_y, title, title_font, TITLE_COLOR, shadow_offset=(5, 8), shadow_blur=10)

    # 拼音装饰 "QINGSHI"
    pinyin_font = get_font(38, bold=False)
    pinyin_y = title_y + 250
    draw_centered_text_with_shadow(draw, pinyin_y, 'Q I N G S H I', pinyin_font, (245, 230, 200, 130), shadow_offset=(2, 3), shadow_blur=4)

    # 装饰分隔线
    line_y = pinyin_y + 70
    draw_decorative_line(draw, line_y, width=320)

    # 副标题
    if subtitle:
        subtitle_font = get_font(42, bold=False)
        subtitle_y = line_y + 50
        draw_centered_text_with_shadow(draw, subtitle_y, subtitle, subtitle_font, SUBTITLE_COLOR, shadow_offset=(2, 4), shadow_blur=5)

    # === 底部区域 ===
    if slogan:
        slogan_font = get_font(36, bold=False)
        # 底部slogan（距离底部150px）
        bbox = draw.textbbox((0, 0), slogan, font=slogan_font)
        sw = bbox[2] - bbox[0]
        slogan_y = H - 150
        # 小装饰线
        draw_decorative_line(draw, slogan_y - 50, width=200, color=(245, 230, 200, 100))
        draw_centered_text_with_shadow(draw, slogan_y, slogan, slogan_font, SLOGAN_COLOR, shadow_offset=(2, 3), shadow_blur=4)

    # 保存为JPEG（转换为RGB）
    rgb_img = Image.new('RGB', img.size, (0, 0, 0))
    rgb_img.paste(img, mask=img.split()[3])
    rgb_img.save(src_path, 'JPEG', quality=92)
    print(f'  [完成] {file_name}')
    return True


def main():
    if not CONFIG_PATH.exists():
        print('海报配置文件不存在:', CONFIG_PATH)
        return

    config = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
    posters = config.get('posters', [])

    print(f'开始合成 {len(posters)} 张海报...')
    success = 0
    for item in posters:
        fn = item.get('file_name', '').strip()
        if not fn:
            continue
        if render_poster(
            fn,
            title=item.get('title', ''),
            subtitle=item.get('subtitle', ''),
            slogan=item.get('slogan', ''),
        ):
            success += 1

    print(f'\n合成完成！成功 {success}/{len(posters)} 张')


if __name__ == '__main__':
    main()

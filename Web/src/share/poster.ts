import { toBlob } from 'html-to-image'
import qrcode from 'qrcode-generator'
import { useShareStore } from '../stores/share'

export interface ShareMeta {
  title: string
  subtitle: string
  filename: string
  layout: 'cards' | 'card'
}

const FONT =
  "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Microsoft YaHei', 'PingFang SC', 'Hiragino Sans GB', sans-serif"


function blobToDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result))
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(blob)
  })
}

/** 把克隆区域里的 <img> 预取为 data URL：CORS 失败的走 wsrv.nl 图片代理，彻底失败就移除，避免 html-to-image 整体失败 */
async function inlineImages(root: HTMLElement): Promise<void> {
  const images = Array.from(root.querySelectorAll('img'))
  await Promise.all(
    images.map(async (img) => {
      const src = img.getAttribute('src') || ''
      if (!src || src.startsWith('data:')) return
      let blob: Blob | null = null
      try {
        const res = await fetch(src, { mode: 'cors' })
        if (res.ok) blob = await res.blob()
      } catch {
        /* CORS */
      }
      if (!blob) {
        try {
          const res = await fetch('https://wsrv.nl/?url=' + encodeURIComponent(src) + '&w=640')
          if (res.ok) blob = await res.blob()
        } catch {
          /* proxy failed */
        }
      }
      if (blob) {
        try {
          img.src = await blobToDataUrl(blob)
        } catch {
          img.remove()
        }
      } else {
        img.remove()
      }
    }),
  )
}

function node<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  css: string,
  text?: string,
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag)
  element.style.cssText = css
  if (text !== undefined) element.textContent = text
  return element
}

/** 把指定区域渲染成海报并打开预览。target 应为 cards 容器或单个 card。 */
export async function shareElement(target: HTMLElement, meta: ShareMeta): Promise<void> {
  const share = useShareStore()
  share.setGenerating(true)

  const dark = document.documentElement.classList.contains('dark')
  const palette = {
    page: dark ? '#0c0d10' : '#f6f7f9',
    text: dark ? '#e8eaee' : '#1f2329',
    muted: dark ? '#a7adb8' : '#5b6470',
    border: dark ? '#26282f' : '#e3e5e9',
  }

  const url = location.href
  const qr = qrcode(0, 'M')
  qr.addData(url)
  qr.make()
  const qrData = qr.createDataURL(4, 0)

  const poster = node(
    'div',
    `position:fixed;left:-100000px;top:0;width:760px;background:${palette.page};color:${palette.text};font-family:${FONT};`,
  )
  poster.setAttribute('data-share-poster', '')

  // 海报头：品牌 + 标题 + 副标题
  const header = node(
    'div',
    'padding:28px 32px 24px;background:linear-gradient(135deg,#1d4ed8 0%,#3b82f6 55%,#60a5fa 100%);color:#fff;',
  )
  const brand = node('div', 'display:flex;align-items:center;gap:10px;')
  const logo = node('img', 'width:32px;height:32px;border-radius:8px;display:block;')
  logo.src = `${import.meta.env.BASE_URL}favicon.svg`
  brand.appendChild(logo)
  brand.appendChild(node('span', 'font-size:15px;font-weight:600;', 'EverydayNews'))
  brand.appendChild(node('span', 'font-size:12px;opacity:.75;', '· 每日新闻'))
  header.appendChild(brand)
  header.appendChild(
    node('h1', 'margin:18px 0 0;font-size:24px;line-height:1.3;font-weight:700;letter-spacing:-.01em;', meta.title),
  )
  header.appendChild(node('p', 'margin:8px 0 0;font-size:13px;opacity:.85;line-height:1.5;', meta.subtitle))
  poster.appendChild(header)

  // 卡片区域（去掉分享按钮与“查看全部”）
  const body = node('div', 'padding:24px 32px 8px;')
  const clone = target.cloneNode(true) as HTMLElement
  clone.querySelectorAll('.share-hide').forEach((element) => element.remove())
  clone.querySelectorAll('img').forEach((img) => {
    img.loading = 'eager'
    img.decoding = 'sync'
  })
  if (meta.layout === 'cards') {
    // 页面上的卡片是 grid + 行跨度；海报里改成两列瀑布流，避免媒体查询按桌面宽度把卡片压扁
    clone.style.display = 'block'
    clone.style.columnCount = '2'
    clone.style.columnGap = '16px'
    clone.style.gridAutoRows = ''
    clone.querySelectorAll('article').forEach((card) => {
      const element = card as HTMLElement
      element.style.gridRowEnd = ''
      element.style.gridColumn = ''
      element.style.marginBottom = '16px'
      element.style.breakInside = 'avoid'
      if (element.classList.contains('md:col-span-2')) {
        element.style.columnSpan = 'all'
      }
    })
  }
  body.appendChild(clone)
  poster.appendChild(body)

  // 海报脚：二维码 + 链接
  const footer = node(
    'div',
    `display:flex;align-items:center;gap:18px;padding:20px 32px 26px;border-top:1px solid ${palette.border};margin-top:8px;`,
  )
  const qrWrap = node(
    'div',
    'width:96px;height:96px;flex:none;background:#fff;border-radius:10px;padding:6px;box-sizing:border-box;',
  )
  const qrImg = node('img', 'width:100%;height:100%;display:block;image-rendering:pixelated;')
  qrImg.src = qrData
  qrWrap.appendChild(qrImg)
  footer.appendChild(qrWrap)

  const info = node('div', 'min-width:0;flex:1;')
  info.appendChild(node('p', `margin:0;font-size:13px;font-weight:600;color:${palette.text};`, '扫码查看原页面'))
  info.appendChild(node('p', `margin:6px 0 0;font-size:11px;line-height:1.5;word-break:break-all;color:${palette.muted};`, url))
  info.appendChild(
    node(
      'p',
      `margin:6px 0 0;font-size:11px;color:${palette.muted};opacity:.8;`,
      'EverydayNews · 每日热搜档案 · 数据来自各平台公开榜单',
    ),
  )
  footer.appendChild(info)
  poster.appendChild(footer)

  document.body.appendChild(poster)
  try {
    await inlineImages(clone)
    await new Promise((resolve) => window.setTimeout(resolve, 80))
    const blob = await toBlob(poster, {
      pixelRatio: meta.layout === 'card' ? 2 : 1.25,
      cacheBust: false,
      backgroundColor: palette.page,
      // 关键：海报节点为了不闪屏放在 left:-100000px，html-to-image 会照抄计算样式；
      // 这里把克隆根节点拉回 (0,0) 正常流，否则画布上只有背景色（全黑/全白）
      style: { position: 'static', left: '0', top: '0' },
      imagePlaceholder:
        'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
    })
    if (!blob) throw new Error('poster render failed')
    share.open(blob, meta.filename, url)
  } finally {
    poster.remove()
    share.setGenerating(false)
  }
}
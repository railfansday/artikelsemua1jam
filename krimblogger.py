import json
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import urllib.request

FEED_URL = "https://raw.githubusercontent.com/railfansday/artikelsemua1jam/main/feed.json"
BLOGGER_POST_EMAIL = os.getenv("BLOGGER_POST_EMAIL", "alamat_rahasia@blogger.com")
SMTP_EMAIL = os.getenv("SMTP_EMAIL", "akunpengirim@gmail.com")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD", "xxxx xxxx xxxx xxxx")
STATE_FILE = "sent_blogger_ids.json"
MAX_POSTS_PER_RUN = 5  # Batasi jumlah kirim per eksekusi agar aman & rapi


def load_sent_ids():
    if not os.path.exists(STATE_FILE):
        return set()
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_sent_ids(ids_set):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(ids_set)), f, indent=2)


def fetch_feed(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    if isinstance(data, list):
        return data
    return data.get("items") or data.get("articles") or data.get("posts") or []


def send_to_blogger(title, html_body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = title
    msg["From"] = SMTP_EMAIL
    msg["To"] = BLOGGER_POST_EMAIL

    full_html = f"""
    <div>
      {html_body}
    </div>
    """
    msg.attach(MIMEText(full_html, "html", "utf-8"))

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
        server.sendmail(SMTP_EMAIL, [BLOGGER_POST_EMAIL], msg.as_string())


def main():
    sent_ids = load_sent_ids()
    items = fetch_feed(FEED_URL)
    sent_count = 0

    # Balik urutan jika feed mengurutkan paling baru di paling atas, lalu proses yang belum terkirim
    for idx, item in enumerate(items):
        if sent_count >= MAX_POSTS_PER_RUN:
            break

        art_id = str(item.get("id") or item.get("guid") or item.get("url") or item.get("link") or f"item-{idx}")
        if art_id in sent_ids:
            continue

        title = (item.get("title") or item.get("headline") or "").strip()
        if not title:
            continue

        body = item.get("content_html") or item.get("content") or item.get("body") or item.get("summary") or item.get("description") or ""
        img = item.get("image") or item.get("thumbnail") or item.get("featured_image") or ""
        src_url = item.get("url") or item.get("link") or ""

        html_parts = []
        if img:
            html_parts.append(f'<p><img src="{img}" alt="{title}" style="max-width:100%;height:auto;" /></p>')
        html_parts.append(body if "<p" in body or "<div" in body else f"<p>{body}</p>")
        if src_url:
            html_parts.append(f'<p><small>Sumber: <a href="{src_url}" rel="nofollow noopener" target="_blank">{src_url}</a></small></p>')

        send_to_blogger(title, "\n".join(html_parts))
        sent_ids.add(art_id)
        sent_count += 1
        print(f"Terkirim ke Blogger: {title}")

    save_sent_ids(sent_ids)
    print(f"Selesai. Total postingan baru dikirim: {sent_count}")


if __name__ == "__main__":
    main()

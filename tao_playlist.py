import gzip
import io
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

DEFAULT_M3U_URLS = [
    "https://raw.githubusercontent.com/iptv-org/iptv/refs/heads/master/streams/vn.m3u",
    "https://dl.dropboxusercontent.com/s/o5vygit34v9ryly71gam4/coban66.m3u?rlkey=auyoon54hfubajt16nc7u7dbn&st=70gyvtcu&dl=0",
]

env_m3u_urls = os.getenv("M3U_URLS", "").strip()
if env_m3u_urls:
    M3U_URLS = [
        u.strip() for u in re.split(r"[\n,]+", env_m3u_urls) if u.strip()
    ]
else:
    M3U_URLS = DEFAULT_M3U_URLS

EPG_URL = (
    os.getenv("EPG_URL", "https://lichphatsong.io.vn/epg.xml").strip()
    or "https://lichphatsong.io.vn/epg.xml"
)
FALLBACK_EPG_FILE = Path("epg_fallback.xml")
OUTPUT_FILE = Path("output.m3u")

TVG_ID_MAP = {
    "AnNinhTV.vn@HD": "antvhd",
    "AnNinhTV.vn@SD": "antvhd",
    "CaMauTV.vn@SD": "camau",
    "CanThoTV.vn@SD": "cantho1",
    "CanThoTV2.vn@SD": "cantho2",
    "CanThoTV3.vn@SD": "cantho3",
    "CaoBangTV.vn@SD": "caobang",
    "DaNangTV1.vn@SD": "danang1",
    "DaNangTV2.vn@SD": "danang2",
    "DakLakTV.vn@HD": "daklak",
    "DienBienTV.vn@SD": "dienbien",
    "DongNaiTV1.vn@SD": "dongnai1",
    "DongNaiTV2.vn@SD": "dongnai2",
    "DongThapTV.vn@SD": "dongthap1",
    "TienGiangTV.vn@SD": "dongthap2",
    "GiaLaiTV.vn@SD": "gialai",
    "HaTinhTV.vn@SD": "hatinh",
    "HanoiTV1.vn@SD": "hanoi1",
    "HanoiTV2.vn@SD": "hanoi2",
    "HTV1.vn@SD": "htv1",
    "HTV1.vn@HD": "htv1",
    "HTV2.vn@HD": "htv2",
    "HTV3.vn@SD": "htv3",
    "HTV3.vn@HD": "htv3",
    "HTV4.vn@HD": "htv4",
    "HTV5.vn@HD": "htv5",
    "HTV7.vn@HD": "htv7hd",
    "HTV7.vn@SD": "htv7hd",
    "HTV7.vn": "htv7hd",
    "HTV7HD.vn@HD": "htv7hd",
    "HTV9.vn@SD": "htv9hd",
    "HTV9.vn@HD": "htv9hd",
    "HTV9.vn": "htv9hd",
    "HTV9HD.vn@HD": "htv9hd",
    "HTVSports.vn@SD": "htvthethaohd",
    "HTVSports.vn@HD": "htvthethaohd",
    "HTVCFamily.vn@SD": "htvcgiadinhhd",
    "HTVCMovies.vn@SD": "htvcphimhd",
    "HTVCWomen.vn@SD": "htvcphunuhd",
    "HungYenTV.vn@SD": "hungyen",
    "LangSonTV.vn@SD": "langson",
    "LaoCaiTV.vn@HD": "laocai",
    "NgheAnTV.vn@SD": "nghean",
    "NgheAnTV.vn@HD": "nghean",
    "ONBiBi.vn@SD": "onbibi",
    "ONCine.vn@SD": "oncine",
    "ONEChannel.vn@HD": "onechannel",
    "ONInfoTV.vn@SD": "oninfotv",
    "ONKids.vn@SD": "onkids",
    "ONLife.vn@SD": "onlife",
    "ONMovies.vn@SD": "onmovies",
    "ONMusic.vn@SD": "onmusic",
    "ONO2TV.vn@SD": "ono2tv",
    "ONPhimViet.vn@SD": "onphimviet",
    "ONStyleTV.vn@SD": "onstyle",
    "ONTrendingTV.vn@SD": "ontrending",
    "ONVFamily.vn@SD": "onvfamily",
    "ONVieDramas.vn@SD": "onviedramas",
    "ONVieGiaiTri.vn@HD": "onviegiaitri",
    "QPVN.vn@HD": "qpvnhd",
    "QuangNgaiTV.vn@HD": "quangngai",
    "SCTV2.vn@SD": "sctv2hd",
    "SCTV3.vn@SD": "sctv3hd",
    "SCTV4.vn@SD": "sctv4hd",
    "SCTV6.vn@SD": "sctv6hd",
    "SCTV7.vn@SD": "sctv7hd",
    "SCTV9.vn@SD": "sctv9hd",
    "SCTV11.vn@SD": "sctv11hd",
    "SCTV12.vn@SD": "sctv12hd",
    "SCTV13.vn@SD": "sctv13hd",
    "SCTV14.vn@SD": "sctv14hd",
    "SCTV16.vn@SD": "sctv16hd",
    "SCTV18.vn@SD": "sctv18hd",
    "SCTV19.vn@SD": "sctv19hd",
    "SCTV20.vn@SD": "sctv20hd",
    "TayNinhTV.vn@SD": "tayninh1",
    "ThaiNguyenTV.vn@SD": "thainguyen",
    "TVBVietnam.vn@SD": "tvbvn",
    "VietnamToday.vn@HD": "vietnamtoday",
    "VinhLongTV1.vn@SD": "vinhlong1hd",
    "VinhLongTV1.vn@HD": "vinhlong1hd",
    "VinhLongTV2.vn@SD": "vinhlong2hd",
    "VinhLongTV3.vn@SD": "vinhlong3hd",
    "VinhLongTV4.vn@SD": "vinhlong4hd",
    "VinhLongTV5.vn@SD": "vinhlong5hd",
    "VTV1.vn@HD": "vtv1hd",
    "VTV2.vn@HD": "vtv2hd",
    "VTV3.vn@HD": "vtv3hd",
    "VTV4.vn@HD": "vtv4hd",
    "VTV5.vn@HD": "vtv5hd",
    "VTV5TayNamBo.vn@HD": "vtv5hdtnb",
    "VTV5TayNguyen.vn@HD": "vtv5hdtn",
    "VTV6.vn@HD": "vtv6hd",
    "VTV7.vn@HD": "vtv7hd",
    "VTV8.vn@HD": "vtv8hd",
    "VTV9.vn@HD": "vtv9hd",
    "VTV10.vn@HD": "vtv10hd",
}

TVG_ID_MAP_LOWER = {k.lower(): v for k, v in TVG_ID_MAP.items()}

TITLE_FALLBACK_MAP = {
    "htv7": "htv7hd",
    "htv7 hd": "htv7hd",
    "htv7 sd": "htv7hd",
    "htv9": "htv9hd",
    "htv9 hd": "htv9hd",
    "htv9 sd": "htv9hd",
    "on vie drama": "onviedramas",
    "on vie dramas": "onviedramas",
    "đồng tháp tv2": "dongthap2",
    "dong thap tv2": "dongthap2",
}


def strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_key(text: str) -> str:
    cleaned = re.sub(r"\s*\([^)]*\)|\s*\[[^\]]*\]", "", text)
    cleaned = re.sub(r"\b(hd|sd|fhd|4k)\b", "", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def clean_alnum(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", strip_accents(text).lower())


def extract_attr(meta_part: str, attr_name: str) -> str:
    match = re.search(rf'\b{re.escape(attr_name)}="([^"]*)"', meta_part, flags=re.IGNORECASE)
    return match.group(1).strip() if match else ""


def set_or_replace_attr(meta_part: str, attr_name: str, value: str) -> str:
    pattern = re.compile(rf'(\s*\b{re.escape(attr_name)}="[^"]*")', flags=re.IGNORECASE)
    replacement = f' {attr_name}="{value}"'
    if pattern.search(meta_part):
        return pattern.sub(replacement, meta_part, count=1)
    return f"{meta_part}{replacement}"


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/xml,text/xml,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": "https://lichphatsong.io.vn/",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data


def fetch_merged_m3u(urls: list[str]) -> str:
    merged_lines: list[str] = ["#EXTM3U"]
    loaded_sources = 0

    for url in urls:
        try:
            content = fetch_bytes(url).decode("utf-8", errors="replace")
            for raw_line in content.splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#EXTM3U"):
                    continue
                merged_lines.append(line)
            loaded_sources += 1
            print(f"Đã tải M3U thành công: {url}")
        except Exception as e:
            print(f"Cảnh báo: Không tải được M3U từ {url} ({e}).", file=sys.stderr)

    if loaded_sources == 0:
        raise RuntimeError("Không tải được bất kỳ nguồn M3U nào.")

    return "\n".join(merged_lines) + "\n"


def extract_icon_url(channel_elem: ET.Element) -> str:
    for icon_el in channel_elem.findall("icon"):
        url = (
            icon_el.attrib.get("src")
            or icon_el.attrib.get("url")
            or icon_el.attrib.get("href")
            or (icon_el.text or "")
        ).strip()
        if url:
            return url
    return ""


def parse_epg_channels(xml_bytes: bytes) -> tuple[dict[str, str], dict[str, str]]:
    icons_by_id: dict[str, str] = {}
    name_to_id: dict[str, str] = {}

    try:
        context = ET.iterparse(io.BytesIO(xml_bytes), events=("end",))
        for _, elem in context:
            if elem.tag == "channel":
                ch_id = (elem.attrib.get("id") or "").strip()
                if ch_id:
                    icon_url = extract_icon_url(elem)
                    if ch_id not in icons_by_id or icon_url:
                        icons_by_id[ch_id] = icon_url

                    for disp_el in elem.findall("display-name"):
                        disp_text = (disp_el.text or "").strip()
                        if disp_text:
                            norm = normalize_key(disp_text)
                            no_accent = clean_alnum(disp_text)
                            if norm and norm not in name_to_id:
                                name_to_id[norm] = ch_id
                            if no_accent and no_accent not in name_to_id:
                                name_to_id[no_accent] = ch_id
                elem.clear()
            elif elem.tag == "programme":
                elem.clear()
    except ET.ParseError as e:
        print(f"Cảnh báo: XML EPG bị lỗi cú pháp giữa chừng ({e}).", file=sys.stderr)

    return icons_by_id, name_to_id


def get_mapped_default(old_tvg_id: str) -> str:
    if not old_tvg_id:
        return ""
    return TVG_ID_MAP.get(old_tvg_id) or TVG_ID_MAP_LOWER.get(old_tvg_id.lower(), "")


def candidate_ids_from_raw(raw_id: str, title: str) -> list[str]:
    candidates: list[str] = []

    def add(val: str) -> None:
        v = val.strip()
        if v and v not in candidates:
            candidates.append(v)

    if raw_id:
        add(raw_id)
        add(raw_id.lower())
        no_region = re.sub(r"\.vn(@[a-z0-9]+)?$", "", raw_id, flags=re.IGNORECASE)
        add(no_region)
        add(no_region.lower())
        no_qual = re.sub(r"(@(hd|sd|fhd)|(hd|sd|fhd))$", "", no_region, flags=re.IGNORECASE)
        add(no_qual)
        add(no_qual.lower())
        alnum = clean_alnum(no_qual)
        add(alnum)
        if alnum:
            add(f"{alnum}hd")
            add(f"{alnum}sd")

    if title:
        clean_t = normalize_key(title)
        add(clean_t)
        alnum_t = clean_alnum(clean_t)
        add(alnum_t)
        if alnum_t:
            add(f"{alnum_t}hd")

    return candidates


def resolve_epg_id(
    old_tvg_id: str,
    title: str,
    icons_by_id: dict[str, str],
    name_to_id: dict[str, str],
) -> tuple[str, bool]:
    mapped_default = get_mapped_default(old_tvg_id)

    if not icons_by_id:
        chosen = mapped_default or old_tvg_id
        return chosen, bool(chosen)

    if mapped_default and mapped_default in icons_by_id:
        return mapped_default, True

    for cand in candidate_ids_from_raw(old_tvg_id, title):
        if cand in icons_by_id:
            return cand, True

    clean_title = normalize_key(title)
    no_accent_title = clean_alnum(title)
    for key in (clean_title, no_accent_title):
        mapped_title_id = TITLE_FALLBACK_MAP.get(key)
        if mapped_title_id and mapped_title_id in icons_by_id:
            return mapped_title_id, True

    for key in (clean_title, no_accent_title):
        if key and key in name_to_id:
            return name_to_id[key], True

    return mapped_default or old_tvg_id, False


def find_icon_url(
    matched_id: str,
    old_tvg_id: str,
    title: str,
    icons_by_id: dict[str, str],
    name_to_id: dict[str, str],
) -> str:
    if not icons_by_id:
        return ""

    if matched_id and icons_by_id.get(matched_id):
        return icons_by_id[matched_id]

    for cand in candidate_ids_from_raw(old_tvg_id, title):
        if icons_by_id.get(cand):
            return icons_by_id[cand]

    clean_title = normalize_key(title)
    no_accent_title = clean_alnum(title)
    for key in (clean_title, no_accent_title):
        mapped_id = TITLE_FALLBACK_MAP.get(key) or name_to_id.get(key)
        if mapped_id and icons_by_id.get(mapped_id):
            return icons_by_id[mapped_id]

    return ""


def build_m3u(
    m3u_text: str,
    icons_by_id: dict[str, str],
    name_to_id: dict[str, str],
) -> tuple[str, int, int, int, list[str], list[str]]:
    lines = [line.strip() for line in m3u_text.splitlines() if line.strip()]
    out_lines = ["#EXTM3U"]
    total = 0
    kept_existing = 0
    fetched_from_epg = 0
    unmatched_epg_ids: list[str] = []
    missing_logos: list[str] = []

    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#EXTINF:"):
            meta_part, title = line.split(",", 1) if "," in line else (line, "")
            title = title.strip()

            old_tvg_id = extract_attr(meta_part, "tvg-id")
            existing_tv_logo = extract_attr(meta_part, "tv-logo")
            existing_tvg_logo = extract_attr(meta_part, "tvg-logo")
            existing_logo = existing_tv_logo or existing_tvg_logo

            matched_id, matched_epg = resolve_epg_id(
                old_tvg_id, title, icons_by_id, name_to_id
            )

            if existing_logo:
                logo_url = existing_logo
                source_type = "existing"
            else:
                logo_url = find_icon_url(
                    matched_id, old_tvg_id, title, icons_by_id, name_to_id
                )
                source_type = "epg" if logo_url else "none"

            updated_meta = meta_part
            if matched_id:
                updated_meta = set_or_replace_attr(updated_meta, "tvg-id", matched_id)

            if source_type == "existing":
                updated_meta = set_or_replace_attr(updated_meta, "tv-logo", logo_url)
                if existing_tvg_logo:
                    updated_meta = set_or_replace_attr(updated_meta, "tvg-logo", existing_tvg_logo)
            elif source_type == "epg":
                updated_meta = set_or_replace_attr(updated_meta, "tv-logo", logo_url)
                updated_meta = set_or_replace_attr(updated_meta, "tvg-logo", logo_url)

            new_extinf = f"{updated_meta},{title}"

            extra_tag_lines: list[str] = []
            stream_url = ""
            j = i + 1
            while j < len(lines):
                candidate_line = lines[j]
                if candidate_line.startswith("#EXTINF:"):
                    break
                if candidate_line.startswith("#"):
                    extra_tag_lines.append(candidate_line)
                    j += 1
                    continue
                stream_url = candidate_line
                break

            if stream_url:
                total += 1
                if source_type == "existing":
                    kept_existing += 1
                elif source_type == "epg":
                    fetched_from_epg += 1

                if not matched_epg:
                    unmatched_epg_ids.append(
                        f"- {title or '(Không tên)'} | old tvg-id: '{old_tvg_id}' | current tvg-id: '{matched_id}'"
                    )

                if not logo_url:
                    missing_logos.append(
                        f"- {title or '(Không tên)'} | old tvg-id: '{old_tvg_id}' | current tvg-id: '{matched_id}'"
                    )

                out_lines.append(new_extinf)
                out_lines.extend(extra_tag_lines)
                out_lines.append(stream_url)
                i = j
        i += 1

    return (
        "\n".join(out_lines) + "\n",
        total,
        kept_existing,
        fetched_from_epg,
        unmatched_epg_ids,
        missing_logos,
    )


def main():
    print(f"Đang tải {len(M3U_URLS)} nguồn M3U và EPG từ {EPG_URL}...")
    try:
        m3u_text = fetch_merged_m3u(M3U_URLS)
    except Exception as e:
        print(f"Lỗi khi tải M3U: {e}", file=sys.stderr)
        sys.exit(1)

    icons_by_id: dict[str, str] = {}
    name_to_id: dict[str, str] = {}

    try:
        epg_bytes = fetch_bytes(EPG_URL)
        icons_by_id, name_to_id = parse_epg_channels(epg_bytes)
        print(f"Đã đọc {len(icons_by_id)} kênh từ {EPG_URL}.")
    except urllib.error.HTTPError as e:
        print(f"Cảnh báo: Không tải được EPG (HTTP {e.code} {e.reason}).", file=sys.stderr)
    except Exception as e:
        print(f"Cảnh báo: Lỗi xử lý EPG ({e}).", file=sys.stderr)

    if not icons_by_id and FALLBACK_EPG_FILE.exists():
        try:
            icons_by_id, name_to_id = parse_epg_channels(FALLBACK_EPG_FILE.read_bytes())
            print(f"Đã đọc {len(icons_by_id)} kênh từ {FALLBACK_EPG_FILE}.")
        except Exception as e:
            print(f"Cảnh báo: Không đọc được {FALLBACK_EPG_FILE} ({e}).", file=sys.stderr)

    (
        result_m3u,
        total,
        kept_existing,
        fetched_from_epg,
        unmatched_epg_ids,
        missing_logos,
    ) = build_m3u(m3u_text, icons_by_id, name_to_id)

    OUTPUT_FILE.write_text(result_m3u, encoding="utf-8")
    print(
        f"Hoàn tất! Xuất {total} kênh ra {OUTPUT_FILE} "
        f"(giữ tv-logo có sẵn: {kept_existing}, lấy tv-logo từ EPG: {fetched_from_epg})."
    )

    if icons_by_id:
        print(f"\n=== Danh sách kênh chưa khớp tvg-id với EPG ({len(unmatched_epg_ids)}) ===")
        if unmatched_epg_ids:
            print("\n".join(unmatched_epg_ids))
        else:
            print("Tất cả kênh đều khớp được EPG.")

        print(f"\n=== Danh sách kênh chưa có tv-logo ({len(missing_logos)}) ===")
        if missing_logos:
            print("\n".join(missing_logos))
        else:
            print("Tất cả kênh đều đã có tv-logo.")
    else:
        print("\nBỏ qua in danh sách khớp EPG/logo vì không tải được dữ liệu kênh từ EPG.")


if __name__ == "__main__":
    main()

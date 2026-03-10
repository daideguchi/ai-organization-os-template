#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


JST = ZoneInfo("Asia/Tokyo")

SCRIPT_DIR = Path(__file__).resolve().parent
PORTAL_ROOT = SCRIPT_DIR.parents[1]
HQ_ROOT = SCRIPT_DIR.parents[3]

PORTAL_TEMPLATE_JSON = PORTAL_ROOT / "30_見本データ" / "portal_data.json"
PORTAL_RUNTIME_DIR = PORTAL_ROOT / "99_runtime"
PORTAL_RUNTIME_JSON = PORTAL_RUNTIME_DIR / "portal_runtime.json"
PORTAL_DB = PORTAL_RUNTIME_DIR / "portal_runtime.sqlite3"
PORTAL_CONFIG_TEMPLATE = PORTAL_ROOT / "30_見本データ" / "portal_runtime_config.template.json"
PORTAL_CONFIG_LOCAL = PORTAL_RUNTIME_DIR / "portal_runtime_config.json"
ORG_CHART_FILE = HQ_ROOT / "90_記録と根拠" / "Z-21_現在の役割配置と組織図.md"

TREE_IGNORE = {
    ".git",
    ".venv",
    ".pytest_cache",
    "__pycache__",
    "node_modules",
    ".DS_Store",
}


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def load_runtime_config() -> tuple[Path, dict[str, object]]:
    if PORTAL_CONFIG_LOCAL.exists():
        return PORTAL_CONFIG_LOCAL, json.loads(read_text(PORTAL_CONFIG_LOCAL))
    if PORTAL_CONFIG_TEMPLATE.exists():
        return PORTAL_CONFIG_TEMPLATE, json.loads(read_text(PORTAL_CONFIG_TEMPLATE))
    return PORTAL_CONFIG_TEMPLATE, {"business_roots": {}}


RUNTIME_CONFIG_PATH, RUNTIME_CONFIG = load_runtime_config()
BUSINESS_ROOTS = RUNTIME_CONFIG.get("business_roots", {})
SAUNA_ROOT = Path(BUSINESS_ROOTS.get("sauna", "__missing_sauna__"))
FX_ROOT = Path(BUSINESS_ROOTS.get("fx", "__missing_fx__"))
YT_ROOT = Path(BUSINESS_ROOTS.get("youtube", "__missing_youtube__"))


def now_jst() -> datetime:
    return datetime.now(JST)


def fmt_jst(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M JST")


def fmt_mtime(path: Path) -> str:
    return fmt_jst(datetime.fromtimestamp(path.stat().st_mtime, JST))


def ensure_uri(path: Path) -> str:
    return path.resolve().as_uri()


def meter_value_from_line(line: str) -> tuple[str, int] | None:
    match = re.match(r"^- (.+?): (\d{1,3})/100$", line.strip())
    if not match:
        return None
    return match.group(1), int(match.group(2))


def parse_meter_file(path: Path) -> dict[str, int]:
    meters: dict[str, int] = {}
    in_code_block = False
    for raw in read_text(path).splitlines():
        if raw.strip().startswith("```"):
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        parsed = meter_value_from_line(raw)
        if parsed:
            label, value = parsed
            meters[label] = value
    return meters


def parse_last_session_block(path: Path) -> dict[str, str]:
    text = read_text(path)
    blocks = [block.strip() for block in re.split(r"(?=^- 日時: )", text, flags=re.MULTILINE) if block.strip().startswith("- 日時:")]
    if not blocks:
        return {}
    block = blocks[-1]
    result: dict[str, str] = {}
    for key in ["日時", "記録者", "立場", "区分"]:
        match = re.search(rf"^- {key}: (.+)$", block, flags=re.MULTILINE)
        if match:
            result[key] = match.group(1).strip()

    for key in ["決まったこと", "未決事項", "次にやること"]:
        section = re.search(rf"^- {key}:\n((?:  - .+\n?)*)", block, flags=re.MULTILINE)
        if section:
            items = [line.replace("  - ", "").strip() for line in section.group(1).splitlines() if line.strip()]
            result[key] = " / ".join(items)
    return result


def parse_last_markdown_table_row(path: Path) -> dict[str, str]:
    lines = [line for line in read_text(path).splitlines() if line.startswith("|")]
    data_lines = [line for line in lines if not re.match(r"^\|[- ]+\|$", line.replace(":", "-"))]
    if len(data_lines) < 3:
        return {}
    header = [cell.strip() for cell in data_lines[0].strip("|").split("|")]
    rows = data_lines[2:]
    last = [cell.strip() for cell in rows[-1].strip("|").split("|")]
    return dict(zip(header, last))


def parse_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_tree(path: Path, max_depth: int = 2) -> str:
    if not path.exists():
        return f"{path.name}\n└─ （見つかりません）"

    lines = [path.name]

    def walk(current: Path, prefix: str, depth: int) -> None:
        if depth > max_depth or not current.exists():
            return
        children = [child for child in sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())) if child.name not in TREE_IGNORE]
        if len(children) > 8:
            children = children[:8]
        for index, child in enumerate(children):
            branch = "└─ " if index == len(children) - 1 else "├─ "
            lines.append(prefix + branch + child.name)
            if child.is_dir():
                extension = "   " if index == len(children) - 1 else "│  "
                walk(child, prefix + extension, depth + 1)

    walk(path, "", 1)
    return "\n".join(lines)


def parse_youtube_board(path: Path) -> tuple[dict[str, int], list[dict[str, str]]]:
    text = read_text(path)
    summary: dict[str, int] = {}
    for key in [
        "channels_total",
        "done_count",
        "wip_count",
        "checkpoint_stale_total",
        "checkpoint_stale_notion",
        "checkpoint_stale_db",
        "checkpoint_order_wait_total",
    ]:
        match = re.search(rf"- {key}: (\d+)", text)
        if match:
            summary[key] = int(match.group(1))

    table_lines = [line for line in text.splitlines() if line.startswith("|")]
    rows: list[dict[str, str]] = []
    if len(table_lines) >= 3:
        header = [cell.strip() for cell in table_lines[0].strip("|").split("|")]
        for line in table_lines[2:]:
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) != len(header):
                continue
            row = dict(zip(header, cells))
            status = row.get("status", "-")
            freshness = row.get("checkpoint_freshness", "-")
            if status != "-" or freshness not in {"-", "ok"}:
                rows.append(row)
    return summary, rows


def parse_fx_health(path: Path) -> dict[str, object]:
    text = read_text(path)
    status = re.search(r"status:\s+\*\*(.+?)\*\*", text)
    hard = re.search(r"hard_issues:\s+`?(\d+)`?", text)
    soft = re.search(r"soft_issues:\s+`?(\d+)`?", text)
    return {
        "status": status.group(1) if status else "UNKNOWN",
        "hard_issues": int(hard.group(1)) if hard else 0,
        "soft_issues": int(soft.group(1)) if soft else 0,
        "text": text,
    }


def build_sauna() -> dict[str, object]:
    meter_path = SAUNA_ROOT / "08_進行管理" / "進捗meter.md"
    session_path = SAUNA_ROOT / "08_進行管理" / "セッション記録.md"
    human_ai_path = SAUNA_ROOT / "09_記録保管" / "06_人間AIやり取り台帳.md"
    team_path = SAUNA_ROOT / "10_開発チーム運営" / "C_台帳" / "C-01_開発チーム体制台帳.csv"

    meters = parse_meter_file(meter_path)
    session = parse_last_session_block(session_path)
    last_human_ai = parse_last_markdown_table_row(human_ai_path)
    team_rows = [row for row in parse_csv_rows(team_path) if row.get("status") == "active"]

    message = {
        "from": session.get("立場", "開発統括AI"),
        "to": "DD",
        "business": "サウナヨーガン事業",
        "subject": "開発チーム組成と案件進捗の最新状態",
        "time": session.get("日時", fmt_mtime(session_path)),
        "body": (
            f"案件全体は {meters.get('案件全体', 0)}/100。"
            f" 直近では {session.get('区分', '進捗更新')} を実施し、"
            f"{session.get('決まったこと', '開発体制を更新')}。"
        ),
        "status_label": "確認用",
        "needs_reply": False,
        "priority": "中",
        "is_new": True,
        "link_hint": "進捗meter、セッション記録、開発チーム体制台帳を確認できます。",
        "source_path": str(session_path),
        "source_href": ensure_uri(session_path),
    }

    members = [
        {
            "display_name": row["role_name"],
            "employee_id": row["role_id"],
            "role": row["category"],
            "affiliation": "サウナヨーガン事業",
            "status": "active",
            "current_work": row["primary_mission"],
            "meter": meters.get("案件全体", 0) if row["role_name"] == "開発統括AI" else meters.get("記録整備", 0),
            "source_path": str(team_path),
        }
        for row in team_rows
        if row["role_name"] in {"開発統括AI", "安全性監査AI", "記録PMO AI"}
    ]

    return {
        "name": "サウナヨーガン事業",
        "status_label": "進行中",
        "meter": meters.get("案件全体", 0),
        "today_focus": session.get("次にやること", "実装と検証を前へ進める"),
        "summary": (
            f"案件全体 {meters.get('案件全体', 0)}/100。"
            f" 提案準備 {meters.get('提案準備', 0)}/100、"
            f" 要件整理 {meters.get('要件整理', 0)}/100、"
            f" テスト納品準備 {meters.get('テスト納品準備', 0)}/100。"
        ),
        "unread_count": 1,
        "matrix_status": "運用中",
        "production_path": str(SAUNA_ROOT),
        "production_href": ensure_uri(SAUNA_ROOT),
        "matrix_path": str(SAUNA_ROOT / "08_進行管理"),
        "matrix_href": ensure_uri(SAUNA_ROOT / "08_進行管理"),
        "log_path": str(SAUNA_ROOT / "09_記録保管"),
        "log_href": ensure_uri(SAUNA_ROOT / "09_記録保管"),
        "directory_tree": build_tree(SAUNA_ROOT),
        "source_note": f"最終セッション: {session.get('日時', fmt_mtime(session_path))}",
        "message": message,
        "members": members,
        "feed": {
            "packet_id": "SAUNA-LIVE-001",
            "flow": "事業 → DD",
            "from": session.get("立場", "開発統括AI"),
            "to": "DD",
            "topic": "サウナヨーガン案件の進捗共有",
            "time": session.get("日時", fmt_mtime(session_path)),
            "status_label": "確認用",
            "note": session.get("次にやること", "バージョン1の実装と検証へ進める"),
            "source_path": str(session_path),
        },
        "human_ai": last_human_ai,
        "updated_at": fmt_mtime(session_path),
    }


def build_fx() -> dict[str, object]:
    health_path = FX_ROOT / "AIが今やっていることを記録するところ" / "latest" / "三者連携_ヘルスチェック.latest.md"
    task_path = FX_ROOT / "AIが今やっていることを記録するところ" / "latest" / "task_id_予約台帳.latest.csv"
    board_path = FX_ROOT / "AIが今やっていることを記録するところ" / "core" / "00_共有ボード.md"

    health = parse_fx_health(health_path)
    tasks = parse_csv_rows(task_path)
    in_progress = [row for row in tasks if row.get("status", "").lower() == "in_progress"]
    latest_task = in_progress[-1] if in_progress else tasks[-1]
    reserved_count = sum(1 for row in tasks if row.get("status") == "reserved")
    score = max(0, 100 - health["hard_issues"] * 10 - health["soft_issues"] * 3)

    message = {
        "from": "Codex（企画検証）",
        "to": "DD",
        "business": "FX事業",
        "subject": "FX三者連携ヘルスチェックが NG です",
        "time": fmt_mtime(health_path),
        "body": (
            f"hard issue {health['hard_issues']} 件、soft issue {health['soft_issues']} 件です。"
            f" 現在は {latest_task.get('target', '-') } を進めています。"
        ),
        "status_label": "要返信",
        "needs_reply": True,
        "priority": "高",
        "is_new": True,
        "link_hint": "ヘルスチェックと task_id 予約台帳を確認してください。",
        "source_path": str(health_path),
        "source_href": ensure_uri(health_path),
    }

    members = [
        {
            "display_name": "Codex（企画検証）",
            "employee_id": latest_task.get("reserved_task_id", "FX-PLAN"),
            "role": "企画検証",
            "affiliation": "FX事業",
            "status": latest_task.get("status", "in_progress"),
            "current_work": latest_task.get("note") or latest_task.get("target", "-"),
            "meter": score,
            "source_path": str(task_path),
        },
        {
            "display_name": "三者連携ヘルスチェック",
            "employee_id": "FX-HEALTH",
            "role": "調整",
            "affiliation": "FX事業",
            "status": str(health["status"]),
            "current_work": f"hard {health['hard_issues']} / soft {health['soft_issues']} を監視中",
            "meter": score,
            "source_path": str(health_path),
        },
    ]

    return {
        "name": "FX事業",
        "status_label": f"ヘルス {health['status']}",
        "meter": score,
        "today_focus": latest_task.get("note") or latest_task.get("target", "ヘルスチェックを整える"),
        "summary": (
            f"三者連携ヘルスチェックは {health['status']}。"
            f" hard issue {health['hard_issues']} 件、soft issue {health['soft_issues']} 件。"
            f" 進行中タスク {len(in_progress)} 件、reserved {reserved_count} 件。"
        ),
        "unread_count": 1 if health["status"] == "NG" else 0,
        "matrix_status": "運用中",
        "production_path": str(FX_ROOT / "dd_fx"),
        "production_href": ensure_uri(FX_ROOT / "dd_fx"),
        "matrix_path": str(task_path),
        "matrix_href": ensure_uri(task_path),
        "log_path": str(board_path),
        "log_href": ensure_uri(board_path),
        "directory_tree": build_tree(FX_ROOT / "AIが今やっていることを記録するところ"),
        "source_note": f"ヘルス更新: {fmt_mtime(health_path)}",
        "message": message,
        "members": members,
        "feed": {
            "packet_id": "FX-LIVE-001",
            "flow": "事業 → DD",
            "from": "FX 三者連携",
            "to": "DD",
            "topic": "ヘルスチェック NG と進行中タスクの共有",
            "time": fmt_mtime(health_path),
            "status_label": "要返信",
            "note": latest_task.get("note") or latest_task.get("target", "-"),
            "source_path": str(health_path),
        },
        "updated_at": fmt_mtime(health_path),
    }


def build_youtube() -> dict[str, object]:
    board_path = YT_ROOT / "factory_commentary" / "ポータル" / "作業ポータル掲示板.md"
    taskboard_path = YT_ROOT / "factory_commentary" / "ssot" / "ops" / "OPS_ACTIVE_TASKBOARD.md"
    memory_path = YT_ROOT / "PROJECT_MEMORY.md"

    summary_counts, active_rows = parse_youtube_board(board_path)
    stale_total = summary_counts.get("checkpoint_stale_total", 0)
    wip_count = summary_counts.get("wip_count", 0)
    score = max(0, 100 - stale_total * 8 - wip_count * 3)

    active_labels = []
    members = []
    for row in active_rows[:3]:
        owner = row.get("owner", "(unassigned)")
        display_name = owner if owner != "(unassigned)" else row.get("updated_by", row.get("CH", "YouTube worker"))
        current_work = f"{row.get('CH')} / {row.get('status')}"
        if row.get("phase") and row.get("phase") != "-":
            current_work += f" / {row.get('phase')}"
        members.append(
            {
                "display_name": display_name,
                "employee_id": row.get("assignment_id", row.get("CH", "YT")),
                "role": "チャンネル担当",
                "affiliation": "YouTube事業",
                "status": row.get("status", "-"),
                "current_work": current_work,
                "meter": score,
                "source_path": str(board_path),
            }
        )
        active_labels.append(f"{row.get('CH')} {row.get('status')}")

    message = {
        "from": "作業ポータル",
        "to": "DD",
        "business": "YouTube事業",
        "subject": "YouTube事業の共通掲示板の状態",
        "time": fmt_mtime(board_path),
        "body": (
            f"33チャンネル中 WIP {wip_count} 件、checkpoint stale {stale_total} 件です。"
            f" 目立つものは {' / '.join(active_labels) if active_labels else '現在大きな詰まりはありません'}。"
        ),
        "status_label": "確認用",
        "needs_reply": False,
        "priority": "中",
        "is_new": True,
        "link_hint": "作業ポータル掲示板と active taskboard を確認できます。",
        "source_path": str(board_path),
        "source_href": ensure_uri(board_path),
    }

    return {
        "name": "YouTube事業",
        "status_label": "運用中",
        "meter": score,
        "today_focus": f"WIP {wip_count} 件 / stale {stale_total} 件を整理する",
        "summary": (
            f"{summary_counts.get('channels_total', 0)}チャンネル中 WIP {wip_count} 件。"
            f" checkpoint stale {stale_total} 件。"
            f" 作業入口は START_HERE と 作業ポータル掲示板です。"
        ),
        "unread_count": stale_total,
        "matrix_status": "運用中",
        "production_path": str(YT_ROOT / "factory_commentary"),
        "production_href": ensure_uri(YT_ROOT / "factory_commentary"),
        "matrix_path": str(board_path),
        "matrix_href": ensure_uri(board_path),
        "log_path": str(memory_path),
        "log_href": ensure_uri(memory_path),
        "directory_tree": build_tree(YT_ROOT / "factory_commentary"),
        "source_note": f"共通掲示板更新: {fmt_mtime(board_path)} / taskboard更新: {fmt_mtime(taskboard_path)}",
        "message": message,
        "members": members,
        "feed": {
            "packet_id": "YT-LIVE-001",
            "flow": "事業 → DD",
            "from": "YouTube 作業ポータル",
            "to": "DD",
            "topic": "WIP と checkpoint stale の共有",
            "time": fmt_mtime(board_path),
            "status_label": "確認用",
            "note": f"WIP {wip_count} / stale {stale_total}",
            "source_path": str(board_path),
        },
        "updated_at": fmt_mtime(board_path),
    }


def build_org_chart(businesses: list[dict[str, object]]) -> tuple[str, list[str]]:
    lines = ["DD", "└─ このMac本部"]
    member_lines: list[str] = []
    for business in businesses:
        lines.append(f"   ├─ {business['name']}")
        for member in business["members"]:
            lines.append(f"   │  ├─ {member['display_name']} / {member['role']}")
            member_lines.append(
                f"| {member['display_name']} | {member['employee_id']} | {member['role']} | {member['affiliation']} | {member['current_work']} | DD |"
            )
    return "\n".join(lines), member_lines


def write_org_chart(diagram: str, businesses: list[dict[str, object]], last_updated: str) -> None:
    _, member_rows = build_org_chart(businesses)
    lines = [
        "# 現在の役割配置と組織図",
        "",
        f"- 更新日: {last_updated}",
        "- 組織名: このMac本部",
        "- 組織ID: ORG-MAC-HQ",
        "- 人間責任者: DD",
        "- 最終更新者: ポータル実データ更新スクリプト",
        "",
        "## 1. 今の見立て",
        "",
        "- この組織は、このMac上でAI組織OSを運用する本部です",
        "- ポータルには、サウナヨーガン、FX、YouTube の3事業を実データで接続しています",
        "- 役割名は、各事業の実ファイルに書かれている現行表記を優先しています",
        "",
        "## 2. テキスト組織図",
        "",
        "```text",
        diagram,
        "```",
        "",
        "## 3. 役割一覧",
        "",
        "| 表示名 | 社員ID | 役職 | 所属 | 主な仕事 | 報告先 |",
        "|---|---|---|---|---|---|",
        *member_rows,
        "",
        "## 4. 一文でまとめる",
        "",
        "`この1枚を見れば、今このMacで見えているAI組織の並びが分かる状態にする。`",
        "",
    ]
    ensure_parent(ORG_CHART_FILE)
    ORG_CHART_FILE.write_text("\n".join(lines), encoding="utf-8")


def parse_portal_time(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M JST").replace(tzinfo=JST)


def write_sqlite(data: dict[str, object]) -> None:
    ensure_parent(PORTAL_DB)
    if PORTAL_DB.exists():
        PORTAL_DB.unlink()

    conn = sqlite3.connect(PORTAL_DB)
    conn.executescript(
        """
        create table metadata (
          key text primary key,
          value text not null
        );
        create table portal_sections (
          section text primary key,
          payload text not null
        );
        create table businesses (
          id integer primary key autoincrement,
          name text,
          status_label text,
          meter integer,
          today_focus text,
          summary text,
          unread_count integer,
          matrix_status text,
          production_path text,
          production_href text,
          matrix_path text,
          matrix_href text,
          log_path text,
          log_href text,
          directory_tree text,
          source_note text,
          updated_at text
        );
        create table inbox_messages (
          id integer primary key autoincrement,
          business_name text,
          sender text,
          subject text,
          time text,
          body text,
          status_label text,
          needs_reply integer,
          priority text,
          is_new integer,
          link_hint text,
          source_path text,
          source_href text
        );
        create table members (
          id integer primary key autoincrement,
          display_name text,
          employee_id text,
          role text,
          affiliation text,
          status text,
          current_work text,
          meter integer,
          source_path text
        );
        create table alerts (
          id integer primary key autoincrement,
          level text,
          title text,
          detail text,
          source_path text,
          source_href text
        );
        create table communication_feed (
          id integer primary key autoincrement,
          packet_id text,
          flow text,
          sender text,
          recipient text,
          topic text,
          time text,
          status_label text,
          note text,
          source_path text,
          source_href text
        );
        """
    )

    conn.executemany("insert into metadata(key, value) values (?, ?)", [(key, str(value)) for key, value in data["metadata"].items()])
    section_rows = [
        ("organization", data["organization"]),
        ("context", data["context"]),
        ("reception", data["reception"]),
        ("summary", data["summary"]),
        ("control_mode", data["control_mode"]),
        ("package_layers", data["package_layers"]),
        ("runner_modes", data["runner_modes"]),
        ("meters", data["meters"]),
        ("org_chart", data["org_chart"]),
        ("mailbox_summary", data["mailbox_summary"]),
        ("role_launchers", data["role_launchers"]),
        ("communication_lines", data["communication_lines"]),
        ("next_actions", data["next_actions"]),
    ]
    conn.executemany(
        "insert into portal_sections(section, payload) values (?, ?)",
        [(section, json.dumps(payload, ensure_ascii=False)) for section, payload in section_rows],
    )

    for business in data["businesses"]:
        conn.execute(
            """
            insert into businesses(
              name, status_label, meter, today_focus, summary, unread_count, matrix_status,
              production_path, production_href, matrix_path, matrix_href,
              log_path, log_href, directory_tree, source_note, updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                business["name"],
                business["status_label"],
                business["meter"],
                business.get("today_focus", ""),
                business["summary"],
                business["unread_count"],
                business["matrix_status"],
                business["production_path"],
                business["production_href"],
                business["matrix_path"],
                business["matrix_href"],
                business["log_path"],
                business["log_href"],
                business["directory_tree"],
                business["source_note"],
                business["updated_at"],
            ),
        )

    for message in data["messages"]:
        conn.execute(
            """
            insert into inbox_messages(
              business_name, sender, subject, time, body, status_label, needs_reply,
              priority, is_new, link_hint, source_path, source_href
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                message["business"],
                message["from"],
                message["subject"],
                message["time"],
                message["body"],
                message["status_label"],
                int(message["needs_reply"]),
                message["priority"],
                int(message["is_new"]),
                message["link_hint"],
                message.get("source_path", ""),
                message.get("source_href", ""),
            ),
        )

    for member in data["members"]:
        conn.execute(
            """
            insert into members(
              display_name, employee_id, role, affiliation, status, current_work, meter, source_path
            ) values (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                member["display_name"],
                member["employee_id"],
                member["role"],
                member["affiliation"],
                member["status"],
                member["current_work"],
                member["meter"],
                member["source_path"],
            ),
        )

    for alert in data["alerts"]:
        conn.execute(
            "insert into alerts(level, title, detail, source_path, source_href) values (?, ?, ?, ?, ?)",
            (
                alert["level"],
                alert["title"],
                alert["detail"],
                alert.get("source_path", ""),
                alert.get("source_href", ""),
            ),
        )

    for feed in data["communication_feed"]:
        conn.execute(
            """
            insert into communication_feed(
              packet_id, flow, sender, recipient, topic, time, status_label, note, source_path, source_href
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                feed["packet_id"],
                feed["flow"],
                feed["from"],
                feed["to"],
                feed["topic"],
                feed["time"],
                feed["status_label"],
                feed["note"],
                feed["source_path"],
                ensure_uri(Path(feed["source_path"])),
            ),
        )

    conn.commit()
    conn.close()


def read_portal_json_from_sqlite() -> dict[str, object]:
    conn = sqlite3.connect(PORTAL_DB)
    conn.row_factory = sqlite3.Row

    sections = {
        row["section"]: json.loads(row["payload"])
        for row in conn.execute("select section, payload from portal_sections order by section").fetchall()
    }

    def rows(query: str) -> list[dict[str, object]]:
        return [dict(row) for row in conn.execute(query).fetchall()]

    payload = {
        "organization": sections["organization"],
        "context": sections["context"],
        "reception": sections["reception"],
        "summary": sections["summary"],
        "control_mode": sections["control_mode"],
        "package_layers": sections["package_layers"],
        "runner_modes": sections["runner_modes"],
        "meters": sections["meters"],
        "org_chart": sections["org_chart"],
        "mailbox_summary": sections["mailbox_summary"],
        "role_launchers": sections["role_launchers"],
        "communication_lines": sections["communication_lines"],
        "next_actions": sections["next_actions"],
        "businesses": rows("select * from businesses order by id"),
        "messages": rows(
            """
            select
              id,
              business_name as business,
              sender as "from",
              subject,
              time,
              body,
              status_label,
              needs_reply,
              priority,
              is_new,
              link_hint,
              source_path,
              source_href
            from inbox_messages
            order by id
            """
        ),
        "members": rows("select * from members order by id"),
        "alerts": rows("select * from alerts order by id"),
        "communication_feed": rows(
            """
            select
              id,
              packet_id,
              flow,
              sender as "from",
              recipient as "to",
              topic,
              time,
              status_label,
              note,
              source_path,
              source_href
            from communication_feed
            order by id
            """
        ),
    }
    conn.close()
    return payload


def build_data() -> dict[str, object]:
    sauna = build_sauna()
    fx = build_fx()
    youtube = build_youtube()
    businesses = [sauna, fx, youtube]

    members = [member for business in businesses for member in business["members"]]
    messages = [business["message"] for business in businesses]
    communication_feed = [business["feed"] for business in businesses]

    overall_meter = round(sum(int(business["meter"]) for business in businesses) / len(businesses))
    waiting_human_decisions = sum(1 for message in messages if message["needs_reply"])
    alerts = []

    if fx["status_label"].endswith("NG"):
        alerts.append(
            {
                "level": "注意",
                "title": "FX事業の三者連携ヘルスチェックが NG です",
                "detail": "planning packet の欠落と freshness lag が残っています。まずヘルスチェックを見てください。",
                "source_path": str(FX_ROOT / "AIが今やっていることを記録するところ" / "latest" / "三者連携_ヘルスチェック.latest.md"),
                "source_href": ensure_uri(FX_ROOT / "AIが今やっていることを記録するところ" / "latest" / "三者連携_ヘルスチェック.latest.md"),
            }
        )

    if sauna["meter"] < 70:
        alerts.append(
            {
                "level": "確認",
                "title": "サウナヨーガン事業は案件全体 69/100 です",
                "detail": "実装準備とテスト納品準備がまだ薄いので、次の優先順位を確認してください。",
                "source_path": str(SAUNA_ROOT / "08_進行管理" / "進捗meter.md"),
                "source_href": ensure_uri(SAUNA_ROOT / "08_進行管理" / "進捗meter.md"),
            }
        )

    if youtube["unread_count"] > 0:
        alerts.append(
            {
                "level": "確認",
                "title": "YouTube事業で checkpoint stale が残っています",
                "detail": "CH05 / CH06 / CH22 まわりの stale:notion を先に整えると見通しが良くなります。",
                "source_path": str(YT_ROOT / "factory_commentary" / "ポータル" / "作業ポータル掲示板.md"),
                "source_href": ensure_uri(YT_ROOT / "factory_commentary" / "ポータル" / "作業ポータル掲示板.md"),
            }
        )

    last_updated = max(parse_portal_time(str(business["updated_at"])) for business in businesses)
    last_updated_text = fmt_jst(last_updated.astimezone(JST))

    diagram, _ = build_org_chart(businesses)
    write_org_chart(diagram, businesses, last_updated_text)

    return {
        "organization": {
            "name": "このMac本部",
            "organization_id": "ORG-MAC-HQ",
            "status": "実データ接続中",
            "last_updated": last_updated_text,
            "note": "ここは、このMac上で動くAI組織の実データ入口です。",
        },
        "context": {
            "terminal_name": "Aさん常駐端末",
            "organization_scope": "このMac本部",
            "organization_id": "ORG-MAC-HQ",
            "agents_file": str(HQ_ROOT / "AGENTS.md"),
            "entry_command": str(HQ_ROOT / "AI組織ポータルを開く.command"),
            "first_file": str(HQ_ROOT / "00_最初にAIへ渡す.md"),
            "log_root": str(HQ_ROOT / "90_記録と根拠" / "Z-20_AI稼働ログ"),
            "runtime_db": str(PORTAL_DB),
            "resident_use": "常駐で人が全体状況を見るための入口",
            "note": f"ポータルの表示は、{RUNTIME_CONFIG_PATH.name} に書かれた実ディレクトリから SQLite と JSON を再生成しています。",
        },
        "reception": {
            "display_name": "Boss",
            "employee_id": "AI-HQ-BOSS",
            "role": "受付 / 総合案内",
            "affiliation": "このMac本部",
            "internal_id": "boss_entry",
            "mode": "やさしい日本語",
            "current_work": "受信ボックスの整理と初回案内",
        },
        "summary": {
            "overall_meter": overall_meter,
            "active_ai_count": len(members),
            "waiting_human_decisions": waiting_human_decisions,
            "active_alerts": len(alerts),
        },
        "control_mode": {
            "current": "標準",
            "label": "Boss を入口にし、必要な役だけ増やす",
            "changed_by": "DD",
            "changed_at": fmt_jst(now_jst()),
            "note": "まずはこの形で進めて、必要なときだけ役を増やします。",
        },
        "package_layers": [
            {"title": "母艦", "note": "この repo です。ルールとポータルを育てる場所です。"},
            {"title": "持ち出しパッケージ", "note": "導入先へ 000_AI組織 を丸ごと置いて使います。"},
            {"title": "スターターキット", "note": "案件の中へ一部だけ入れたい時に使う実用品です。"},
        ],
        "runner_modes": [
            {"title": "標準", "name": "Boss Codex", "note": "最初はこれです。聞き取りをして、必要な役だけ増やします。"},
            {"title": "補助", "name": "役ごとの Codex", "note": "企画、検証、記録などを分けたい時だけ増やします。"},
            {"title": "常駐", "name": "Codex exec / Gemini CLI / QNT / O-Polling", "note": "定期監視、同期、meter更新などの定型作業向けです。"},
        ],
        "meters": [{"label": business["name"], "value": business["meter"]} for business in businesses],
        "members": members,
        "org_chart": {
            "file_path": str(ORG_CHART_FILE),
            "updated_at": last_updated_text,
            "diagram": diagram,
        },
        "messages": messages,
        "alerts": alerts,
        "mailbox_summary": {
            "new_packets": len(messages),
            "waiting_reply": waiting_human_decisions,
            "working": sum(1 for member in members if str(member["status"]).lower() in {"active", "in_progress", "wip"}),
            "closed_today": 0,
            "note": "この数字は、各事業の実ファイルから毎回作り直しています。",
        },
        "businesses": businesses,
        "communication_feed": communication_feed,
        "role_launchers": [
            {
                "role_name": "Boss",
                "directory": str(HQ_ROOT),
                "first_read": "AGENTS.md",
                "prompt_file": "62_受付とボスのひな形/ボスに与えるプロンプト/01_ボス.md",
                "note": "最初の相談を受けて、必要な役を決めます。",
            }
        ],
        "communication_lines": [
            {
                "line_name": "DD ↔ 各事業",
                "from": "このMac本部",
                "to": "サウナヨーガン / FX / YouTube",
                "packet_template": "E-14_本部報告_連携パケットテンプレート.md",
                "return_path": "各事業の進行管理・記録ファイル",
                "note": "実データは各事業の正本ファイルから再生成しています。",
            }
        ],
        "next_actions": [
            "受信ボックスで要返信のものから確認する",
            "事業ページで本番フォルダとマトリックスへの導線を確認する",
            "各事業の正本ファイルを更新したら、ポータルを開き直して再同期する",
        ],
        "metadata": {
            "generated_at": fmt_jst(now_jst()),
            "generator": str(Path(__file__).resolve()),
            "hq_root": str(HQ_ROOT),
            "config_path": str(RUNTIME_CONFIG_PATH),
        },
    }


def main() -> None:
    data = build_data()
    write_sqlite(data)
    payload = read_portal_json_from_sqlite()
    ensure_parent(PORTAL_RUNTIME_JSON)
    PORTAL_RUNTIME_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "portal_runtime_json": str(PORTAL_RUNTIME_JSON),
                "portal_template_json": str(PORTAL_TEMPLATE_JSON),
                "portal_db": str(PORTAL_DB),
                "org_chart": str(ORG_CHART_FILE),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

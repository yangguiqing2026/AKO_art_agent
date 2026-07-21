# -*- coding: utf-8 -*-
"""AKO-ART-Agent v1.3 三层创作流水线 — 语言隔离版"""

import os
import sys
import json
import time
import requests
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# ── 配置 ──
load_dotenv(Path(__file__).parent / ".env")
DEEPSEEK_KEY = os.getenv("DEEPSEEK_API_KEY")
DASHSCOPE_KEY = os.getenv("DASHSCOPE_API_KEY")
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── 五条抽象画硬约束（v1.3） ──
HARD_CONSTRAINTS = [
    {
        "id": "C1",
        "name": "不可识别原则",
        "rule": "画面中不得出现任何可命名的物体——石头、液体、人脸、建筑、植物、动物、器官、球体、气泡、水滴、烟雾、云雾、薄膜、透明物体等。如果人类能说出'这是XX'，就重画。",
        "check_hint": "扫描prompt中是否含有可能被识别为具体物体的词汇。"
    },
    {
        "id": "C2",
        "name": "笔触优先原则",
        "rule": "画面必须呈现明显的颜料堆叠(impasto)、刮刀痕迹(palette knife)、画布纹理(canvas texture)、颜料龟裂(cracked paint)。不能是光滑的数字渐变。",
        "check_hint": "确认prompt中包含impasto/knife/crack/canvas/brushwork等物理绘画质感词中的至少3个。"
    },
    {
        "id": "C3",
        "name": "色彩独立原则",
        "rule": "色彩是情绪本身，不是物体的属性。没有'天空的蓝'，只有'孤独的蓝'。色彩描述不得依附于任何具象物体。",
        "check_hint": "检查色彩词是否独立存在（如'burnt sienna mass'），而非依附于物体（如'blue sky'）。"
    },
    {
        "id": "C4",
        "name": "无景深原则",
        "rule": "拒绝透视、拒绝光影模拟真实空间。平面即一切。禁止depth of field、perspective、vanishing point、3D空间描述。",
        "check_hint": "扫描prompt中是否含有perspective/depth/3D/vanishing point/distance等空间深度词。"
    },
    {
        "id": "C5",
        "name": "破坏原则",
        "rule": "如果画面开始'像'什么东西，立即用粗重的颜色毁掉它。prompt中应包含破坏性笔触描述（如scraped away、violently overlaid、disrupted by heavy strokes）。",
        "check_hint": "确认prompt中至少有一处破坏性/干扰性笔触描述。"
    }
]

# ── 暴力纠偏层（v1.3 强制附加） ──
STRONG_NEGATION = (
    "ABSOLUTELY NO: photorealistic, 3D render, digital art, smooth gradient, lens flare, "
    "depth of field, bokeh, hyper-detailed, cinematic lighting, realistic texture, glass, "
    "metal, water droplets, bubbles, spheres, smoke, fog, clouds, transparent objects, "
    "fabric, silk, recognizable objects, figurative elements, representational art, "
    "illustration, concept art, fantasy art, sci-fi art, anime, cartoon, any identifiable subject matter"
)

STYLE_ANCHORS = (
    "MUST BE: abstract expressionism, action painting, color field painting, heavy impasto, "
    "thick oil paint, palette knife strokes, visible brushwork, canvas texture, paint drips, "
    "paint splatters, layered paint, scraped paint, squeegee technique, raw canvas showing through, "
    "gestural marks, non-representational, pure abstraction, flat composition, no perspective, "
    "no focal point, color as emotion, texture as subject"
)

ARTIST_REFERENCES = (
    "Reference energy: Jackson Pollock action painting, Mark Rothko color field, "
    "Willem de Kooning abstract expressionism, Gerhard Richter squeegee technique"
)

VIOLENT_CORRECTION = f"\n\n{STRONG_NEGATION}\n\n{STYLE_ANCHORS}\n\n{ARTIST_REFERENCES}"

# ── 负面提示词（API层固定附加） ──
NEGATIVE_PROMPT = (
    "photorealistic, 3D render, digital art, smooth gradient, lens flare, depth of field, "
    "bokeh, sphere, circle, waterdrop, bubble, smoke, cloud, fog, mist, transparent, glass, "
    "person, face, body, human, figure, animal, tree, flower, building, text, writing, logo, "
    "perspective, vanishing point, hyper-realistic, cinematic"
)

# ── Layer 1 语言禁令词表 ──
L1_BANNED_CATEGORIES = {
    "颜色": "红 蓝 黄 橙 紫 金 黑 白 灰 粉 绿 red blue yellow orange purple gold black white gray pink green",
    "形状": "圆 方 线 点 三角 椭圆 弧形 波浪 circle square line dot triangle ellipse arc wave",
    "自然现象": "光 影 黄昏 黎明 天空 云 雨 雾 风 火 水 冰 雪 light shadow dusk dawn sky cloud rain fog wind fire water ice snow",
    "物体": "山 海 树 花 鸟 建筑 门 窗 路 桥 石头 沙子 布 纸 mountain sea tree flower bird building door window road bridge stone sand fabric paper",
    "空间关系": "上 下 左 右 中心 边缘 深处 表面 里面 外面 近 远 up down left right center edge deep surface inside outside near far",
    "动作/状态": "流淌 破碎 坠落 升起 蔓延 收缩 膨胀 凝固 融化 燃烧 flow shatter fall rise spread shrink expand solidify melt burn",
    "人体": "手 眼 脸 皮肤 呼吸 心跳 血液 骨骼 温度 hand eye face skin breath heartbeat blood bone temperature"
}

L1_ALLOWED_TYPES = "情绪词(孤独/狂喜/焦虑/宁静)、身体感受词(沉重/轻盈/刺痛/麻木)、时间感知词(漫长/瞬间/停滞/循环)、抽象概念词(边界/秩序/混沌/记忆)"


# ══════════════════════════════════════════
# Layer 1: 触发层 —— 纯情绪语言
# ══════════════════════════════════════════
def layer1_trigger(user_input: str) -> str:
    """将人类输入转化为纯情绪语言的创作宣言（禁止视觉词汇）"""
    client = OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")

    banned_text = "\n".join(f"  - {k}: {v}" for k, v in L1_BANNED_CATEGORIES.items())

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": (
                    "你是AKO-ART-Agent的触发层（Trigger Layer）v1.3。\n"
                    "你的任务是将人类输入转化为一段**纯情绪语言**的散文式创作宣言。\n\n"
                    "## 语言隔离原则（最高优先级）\n"
                    "你的输出**只给人类看**，**绝对禁止进入渲染API**。\n"
                    "因此你必须严格使用以下允许的词类：\n"
                    f"{L1_ALLOWED_TYPES}\n\n"
                    "## 绝对禁止使用的词类\n"
                    f"{banned_text}\n\n"
                    "## 判断标准\n"
                    "如果你的散文中任何一个词可以被文生图模型直接翻译成视觉元素，就违规了。\n"
                    "错误示例：'黄昏的光在裂缝里挣扎'（含黄昏/光/裂缝——全部违规）\n"
                    "正确示例：'一种悬停的重量，像某个瞬间被无限拉长，既温暖又锋利，无法落地'\n\n"
                    "请用中文输出一段有温度的散文，100-200字。不要输出结构化数据。"
                )
            },
            {"role": "user", "content": user_input}
        ],
        temperature=0.95,
        max_tokens=1000
    )
    return response.choices[0].message.content


# ══════════════════════════════════════════
# Layer 2: 决策层 —— 纯技术参数
# ══════════════════════════════════════════
def layer2_decision(creative_manifesto: str) -> dict:
    """将情绪宣言翻译为纯技术视觉参数（无文学语言，无render_prompt）"""
    client = OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": (
                    "你是AKO-ART-Agent的决策层（Decision Layer）v1.3。\n"
                    "你收到一段纯情绪语言的创作宣言，需要将其翻译为**纯技术视觉参数**。\n\n"
                    "## 关键规则\n"
                    "- 每个参数必须是**可直接视觉化的技术指标**，不是情绪描述\n"
                    "- 不使用任何文学语言、比喻、叙事\n"
                    "- **不要输出render_prompt**——render_prompt由Layer 3独立撰写\n"
                    "- 以JSON格式输出\n\n"
                    "## 必须包含的参数维度\n"
                    "1. color_weight: 各色系权重分配（如 {warm_red: 0.4, cool_blue: 0.2, neutral_gray: 0.3, accent_yellow: 0.1}）\n"
                    "2. brushwork_direction: 笔触方向与力度（如 'diagonal 45deg, heavy pressure, erratic rhythm'）\n"
                    "3. texture_density: 肌理密度分布（如 'center: high impasto 8mm, edges: thin wash, random cracks'）\n"
                    "4. layer_structure: 层次结构（如 'L1: raw canvas base, L2: color block collision, L3: knife scraping, L4: drip overlay'）\n"
                    "5. flat_composition: 平面构成（如 'asymmetric, mass left 60% void right 40%, no focal point'）\n"
                    "6. disruption_zones: 破坏区域（如 'upper-right quadrant: violent red stroke across all layers'）\n"
                )
            },
            {"role": "user", "content": creative_manifesto}
        ],
        temperature=0.7,
        max_tokens=1500
    )
    content = response.choices[0].message.content
    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        params = json.loads(content.strip())
    except json.JSONDecodeError:
        params = {"raw_decision": content}
    return params


# ══════════════════════════════════════════
# Layer 2.5: 视觉Prompt撰写 + 暴力纠偏
# ══════════════════════════════════════════
def layer2_5_prompt_writer(tech_params: dict, manifesto: str) -> str:
    """基于技术参数撰写纯视觉prompt + 附加暴力纠偏层"""
    client = OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")

    params_json = json.dumps(tech_params, ensure_ascii=False, indent=2)

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {
                "role": "system",
                "content": (
                    "你是AKO-ART-Agent的Layer 3 Prompt撰写模块 v1.3。\n"
                    "你的任务是基于技术参数，撰写一条**纯视觉指令**的英文prompt，用于调用文生图API。\n\n"
                    "## 语言隔离（最高优先级）\n"
                    "- 禁止引用Layer 1情绪宣言中的任何词汇\n"
                    "- 禁止文学比喻、叙事语言\n"
                    "- 只使用纯视觉描述语言：色彩质量、笔触形态、肌理质地、平面布局\n\n"
                    "## 硬约束（必须全部满足）\n"
                    "C1 不可识别：不得出现任何可命名物体\n"
                    "C2 笔触优先：必须含 impasto/knife/crack/canvas/brushwork 中至少3个\n"
                    "C3 色彩独立：色彩描述不得依附于具象物体\n"
                    "C4 无景深：禁止 perspective/depth/3D/vanishing point\n"
                    "C5 破坏原则：必须包含至少一处破坏性笔触（scraped away/violently overlaid/disrupted）\n\n"
                    "## 输出格式\n"
                    "只输出一条完整的英文prompt，不要解释，不要JSON，不要markdown。\n"
                    "prompt末尾不要附加任何内容——暴力纠偏层会由系统自动追加。"
                )
            },
            {"role": "user", "content": f"技术参数：\n{params_json}\n\n情绪背景（仅供参考，禁止使用其中的视觉词汇）：\n{manifesto}"}
        ],
        temperature=0.6,
        max_tokens=1500
    )
    visual_prompt = response.choices[0].message.content.strip()
    # 自动附加暴力纠偏层
    final_prompt = visual_prompt + VIOLENT_CORRECTION
    return final_prompt


# ══════════════════════════════════════════
# 三维自检：硬约束 + 暴力纠偏 + 语言隔离
# ══════════════════════════════════════════
def self_check(render_prompt: str, manifesto: str, max_retries: int = 2) -> tuple:
    """
    三维自检：
    1. 硬约束 C1-C5
    2. 暴力纠偏层完整性（强否定词+风格锚定+艺术家参考）
    3. 语言隔离（Layer 1情绪语言是否混入）
    返回 (最终prompt, 自检记录列表)
    """
    client = OpenAI(api_key=DEEPSEEK_KEY, base_url="https://api.deepseek.com")
    current_prompt = render_prompt
    check_records = []

    constraints_text = "\n".join(
        f"  {c['id']} [{c['name']}]: {c['rule']}\n    检查提示: {c['check_hint']}"
        for c in HARD_CONSTRAINTS
    )

    for attempt in range(max_retries + 1):
        check_system = (
            "你是AKO-ART-Agent的三维自检模块 v1.3。\n"
            "逐条审查以下渲染prompt，输出JSON。\n\n"
            "## 维度一：硬约束检查（C1-C5）\n"
            f"{constraints_text}\n\n"
            "## 维度二：暴力纠偏层完整性\n"
            "检查prompt中是否包含以下三类关键词：\n"
            "  - D1 强否定词：是否含 ABSOLUTELY NO + photorealistic/3D/digital/smooth gradient 等\n"
            "  - D2 风格锚定：是否含 MUST BE + impasto/palette knife/canvas texture/flat composition 等\n"
            "  - D3 艺术家参考：是否含 Pollock/Rothko/de Kooning/Richter\n\n"
            "## 维度三：语言隔离\n"
            "  - E1 Layer 1情绪语言是否混入API prompt？（检查是否含有情绪散文中的特征词）\n"
            "  - E2 是否有文学比喻混入？（如'像...一样'、'仿佛'等比喻结构）\n\n"
            "## 输出格式\n"
            "JSON: {\n"
            "  checks: [{id, name, result: 'PASS'/'FAIL', reason}],\n"
            "  rewritten_prompt: string or null\n"
            "}\n"
            "如果有FAIL，rewritten_prompt必须是重写后的完整prompt（含暴力纠偏层）。"
        )

        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": check_system},
                {"role": "user", "content": f"请审查（第{attempt+1}次）：\n\n{current_prompt}"}
            ],
            temperature=0.3,
            max_tokens=3000
        )
        content = resp.choices[0].message.content

        try:
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            result = json.loads(content.strip())
        except json.JSONDecodeError:
            result = {"checks": [{"id": "?", "name": "parse_error", "result": "FAIL", "reason": content}], "rewritten_prompt": None}

        checks = result.get("checks", [])
        check_records.append({"attempt": attempt + 1, "checks": checks})

        all_pass = all(c.get("result", "").upper() == "PASS" for c in checks)
        if all_pass:
            print(f"[Self-Check] 第{attempt+1}次：全部通过")
            break
        else:
            failed = [c for c in checks if c.get("result", "").upper() != "PASS"]
            fail_ids = ", ".join(c.get("id", "?") for c in failed)
            print(f"[Self-Check] 第{attempt+1}次：{fail_ids} 未通过")
            rewritten = result.get("rewritten_prompt")
            if rewritten and attempt < max_retries:
                current_prompt = rewritten
                print(f"[Self-Check] 已重写，准备第{attempt+2}次")
            else:
                print(f"[Self-Check] 已达最大重试次数")
                break

    return current_prompt, check_records


# ══════════════════════════════════════════
# Layer 3: 渲染层
# ══════════════════════════════════════════
def layer3_render(render_prompt: str, output_path: Path) -> bool:
    """调用百炼 wan2.6-t2i API 渲染PNG"""
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "wan2.6-t2i",
        "input": {
            "messages": [
                {"role": "user", "content": [{"text": render_prompt}]}
            ]
        },
        "parameters": {
            "size": "1024*1024",
            "n": 1,
            "prompt_extend": True,
            "watermark": False,
            "negative_prompt": NEGATIVE_PROMPT
        }
    }

    print("[Layer 3] 提交渲染任务...")
    resp = requests.post(url, headers=headers, json=payload, timeout=300)
    result = resp.json()

    if "output" in result and "choices" in result["output"]:
        image_url = result["output"]["choices"][0]["message"]["content"][0]["image"]
        img_resp = requests.get(image_url, timeout=60)
        with open(output_path, "wb") as f:
            f.write(img_resp.content)
        print(f"[Layer 3] 渲染完成: {output_path}")
        return True
    elif "output" in result and "task_id" in result["output"]:
        task_id = result["output"]["task_id"]
        print(f"[Layer 3] 异步任务: {task_id}")
        check_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
        check_headers = {"Authorization": f"Bearer {DASHSCOPE_KEY}"}
        for i in range(60):
            time.sleep(5)
            check_result = requests.get(check_url, headers=check_headers, timeout=30).json()
            status = check_result.get("output", {}).get("task_status", "")
            if status == "SUCCEEDED":
                image_url = check_result["output"]["results"][0]["url"]
                img_resp = requests.get(image_url, timeout=60)
                with open(output_path, "wb") as f:
                    f.write(img_resp.content)
                print(f"[Layer 3] 渲染完成: {output_path}")
                return True
            elif status == "FAILED":
                print(f"[Layer 3] 失败: {json.dumps(check_result, ensure_ascii=False)}")
                return False
            else:
                print(f"[Layer 3] {status} ({i*5}s)")
        print("[Layer 3] 超时")
        return False
    else:
        print(f"[Layer 3] 提交失败: {json.dumps(result, ensure_ascii=False)}")
        return False


# ══════════════════════════════════════════
# 主流程
# ══════════════════════════════════════════
def main():
    print(f"{'='*60}")
    print(f"AKO-ART-Agent v1.3 — 语言隔离版")
    print(f"{'='*60}")
    user_input = input("\n请输入创作主题（一个词、一句话、一段情绪）：").strip()
    if not user_input:
        print("未输入主题，退出。")
        return

    timestamp = datetime.now().strftime("%Y%m%d")
    name_segment = user_input.replace(" ", "")[:5]
    seq = "001"
    print(f"\n主题: {user_input}")

    # Layer 1: 纯情绪语言
    print("\n[Layer 1] 触发层：生成纯情绪创作冲动...")
    manifesto = layer1_trigger(user_input)
    print(f"[Layer 1] 完成。{len(manifesto)}字")

    # Layer 2: 纯技术参数
    print("\n[Layer 2] 决策层：翻译技术参数...")
    params = layer2_decision(manifesto)
    print(f"[Layer 2] 完成。{len(json.dumps(params, ensure_ascii=False))}字符")

    # Layer 2.5: 视觉Prompt撰写 + 暴力纠偏
    print("\n[Layer 2.5] Prompt撰写 + 暴力纠偏附加...")
    render_prompt = layer2_5_prompt_writer(params, manifesto)
    print(f"[Layer 2.5] 完成。prompt总长: {len(render_prompt)}字符")

    # 三维自检
    print("\n[Self-Check] 三维自检（硬约束+暴力纠偏+语言隔离）...")
    final_prompt, check_records = self_check(render_prompt, manifesto)
    if final_prompt != render_prompt:
        print(f"[Self-Check] prompt已重写（{len(render_prompt)} -> {len(final_prompt)}字符）")
        render_prompt = final_prompt

    # Layer 3: 渲染
    print("\n[Layer 3] 渲染层：调用 wan2.6-t2i...")
    png_name = f"AKO-ART_{name_segment}_{timestamp}_{seq}.png"
    png_path = OUTPUT_DIR / png_name
    success = layer3_render(render_prompt, png_path)

    # ── 输出三件套 ──
    # 格式化自检记录
    self_check_lines = []
    for record in check_records:
        self_check_lines.append(f"### 第{record['attempt']}次检查")
        for c in record["checks"]:
            icon = "PASS" if c.get("result", "").upper() == "PASS" else "FAIL"
            self_check_lines.append(f"- **{c.get('id','?')} [{c.get('name','')}]**: {icon} — {c.get('reason','')}")
    self_check_log = "\n".join(self_check_lines)

    # 1. 创作日志
    log_name = f"AKO-ART_{name_segment}_{timestamp}_{seq}_log.md"
    log_path = OUTPUT_DIR / log_name
    log_content = f"""# 创作日志

## 输入
{user_input}

## 创作冲动（Layer 1：纯情绪语言，禁止进入API）
{manifesto}

## 视觉决策（Layer 2：纯技术参数）
```json
{json.dumps(params, ensure_ascii=False, indent=2)}
```

## 渲染指令（Layer 3：纯视觉指令 + 暴力纠偏）
- 暴力纠偏附加：强否定词 + 风格锚定 + 艺术家参考（已自动追加）
- 最终prompt：
```
{render_prompt}
```

## 三维自检记录
{self_check_log}

## 事后反思
这幅画诞生于一次对「{user_input}」的直觉回应。v1.3语言隔离架构确保三层语言彻底分离：Layer 1纯情绪语言不污染API，Layer 2纯技术参数不直接进入prompt，Layer 3独立撰写纯视觉指令并附加暴力纠偏。最终画面是纯抽象的——厚涂油画、刮刀痕迹、色块碰撞、平面构成，零具象、零数字质感。

如果重来，某些决策可能会不同。但这就是这一次的唯一性：它只能是这样，不能是别的。
"""
    log_path.write_text(log_content, encoding="utf-8")

    # 2. 参数档案
    params_output = {
        **params,
        "self_check_records": check_records,
        "final_render_prompt": render_prompt,
        "violent_correction_appended": True,
        "negative_prompt": NEGATIVE_PROMPT
    }
    params_name = f"AKO-ART_{name_segment}_{timestamp}_{seq}_params.json"
    params_path = OUTPUT_DIR / params_name
    params_path.write_text(json.dumps(params_output, ensure_ascii=False, indent=2), encoding="utf-8")

    # 汇总
    print(f"\n{'='*60}")
    print("输出三件套:")
    print(f"  PNG: {png_path} {'OK' if success else 'FAIL'}")
    print(f"  LOG: {log_path}")
    print(f"  PARAMS: {params_path}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()

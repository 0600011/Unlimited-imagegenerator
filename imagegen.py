import random
import os
import urllib.parse
import requests
from colorama import Fore, Style, init
init(autoreset=True)

STYLE_TEMPLATES = {
    "cinema": " Shot in native IMAX 65mm and ARRI ALEXA LF with anamorphic lenses, color graded in HDR10/Dolby Vision, mastered in 4K DCI, utilizing dynamic lighting, practical effects, deep depth of field, authentic set design, golden hour cinematography, and multi-cam Steadicam, drone, and gimbal setups for immersive wide-to-intimate shots",
    "realistic": " real life intricate footage scene captured photo",
    "photography": " hyperrealistic professional ultra intricately detailed photography ",
    "fantasy": " epic fantasy, vibrant colors, surreal composition"
}

POPULAR_RESOLUTIONS = [
    (512, 512, "512x512"),
    (768, 768, "768x768"),
    (1024, 1024, "1024x1024 (人気)"),
    (1920, 1080, "1920x1080 (フルHD横長)"),
    (2048, 2048, "2048x2048 (最大スクエア)")
]

def input_with_default(prompt_text, default):
    val = input(f"{Fore.CYAN}{prompt_text}{Style.RESET_ALL} [{Fore.YELLOW}{default}{Style.RESET_ALL}]: ").strip()
    return val if val else default

def menu_select(prompt_text, options, default_index=0):
    print(f"\n{Fore.GREEN}{prompt_text}{Style.RESET_ALL}")
    for i, opt in enumerate(options):
        default_mark = f" {Fore.YELLOW}<<デフォルト>>{Style.RESET_ALL}" if i == default_index else ""
        print(f"  {Fore.CYAN}{i}{Style.RESET_ALL}: {opt}{default_mark}")
    choice = input(f"番号入力 [デフォルト={default_index}]: ").strip()
    if choice.isdigit() and int(choice) < len(options):
        return int(choice)
    else:
        return default_index

def output_filename_with_default(prompt_text, default):
    s = input(f"{prompt_text} [{default}]: ").strip()
    filename = s if s else default
    root, ext = os.path.splitext(filename)
    if not ext:
        filename += ".png"
    return filename

def select_resolution():
    while True:
        print(f"\n{Fore.GREEN}解像度を選択してください{Style.RESET_ALL}")
        for i, (w, h, label) in enumerate(POPULAR_RESOLUTIONS):
            print(f"  {Fore.CYAN}{i}{Style.RESET_ALL}: {label}")
        print(f"  {Fore.CYAN}{len(POPULAR_RESOLUTIONS)}{Style.RESET_ALL}: カスタム解像度")
        choice = input("番号入力: ").strip()
        if choice.isdigit():
            idx = int(choice)
            if idx < len(POPULAR_RESOLUTIONS):
                w, h, _ = POPULAR_RESOLUTIONS[idx]
                return w, h
            elif idx == len(POPULAR_RESOLUTIONS):
                try:
                    w = int(input("幅(px/64-2048): ").strip())
                    h = int(input("高さ(px/64-2048): ").strip())
                    if 64 <= w <= 2048 and 64 <= h <= 2048:
                        return w, h
                    else:
                        print(f"{Fore.RED}無効な範囲です。64～2048の間で指定してください{Style.RESET_ALL}")
                except ValueError:
                    print(f"{Fore.RED}数値を入力してください{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}無効な番号です{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}番号を入力してください{Style.RESET_ALL}")

def main():
    print(f"\n{Fore.MAGENTA}=== 無制限画像生成プログラム ==={Style.RESET_ALL}")

    prompt = input(f"{Fore.CYAN}プロンプトを入力してください{Style.RESET_ALL}: ").strip()
    while not prompt:
        prompt = input(f"{Fore.RED}プロンプトは必須です。再入力してください: {Style.RESET_ALL}").strip()

    style_options = ["なし", "cinema", "realistic", "photography", "fantasy"]
    style = style_options[menu_select("スタイルを選択してください", style_options, default_index=0)]

    model_options = ["turbo", "flux"]
    model = model_options[menu_select("モデルを選択してください (NSFWはturbo推奨)", model_options, default_index=0)]

    width, height = select_resolution()

    seed_choice = input_with_default("シード値を指定（'random'でランダム生成）", "random")
    if seed_choice.lower() == "random":
        seed = random.randint(0, 999)
        print(f"{Fore.GREEN}シードはランダム値: {seed}{Style.RESET_ALL}")
    else:
        try:
            seed = int(seed_choice)
        except ValueError:
            print(f"{Fore.RED}無効な値です。ランダムな値を使用します。{Style.RESET_ALL}")
            seed = random.randint(0, 999)

    style_text = STYLE_TEMPLATES.get(style)
    output_filename = output_filename_with_default("出力ファイル名", "output.png")

    print(f"\n{Fore.YELLOW}--- 出力ファイル名: {output_filename} ---{Style.RESET_ALL}")
    prompt_with_style = prompt + ((" " + style_text) if style_text else "")

    try:
        import json
        trans_url = "https://translate.evex.land/?content={}&target=en".format(
            urllib.parse.quote_plus(prompt_with_style)
        )
        res = requests.get(trans_url, timeout=10)
        res.raise_for_status()
        text = res.text.strip()
        try:
            j = json.loads(text)
            translated = j[0]["translated"] if isinstance(j, list) and j and "translated" in j[0] else text
        except Exception:
            translated = text
    except Exception:
        print(f"{Fore.RED}× 英訳失敗 (もともとのプロンプトを使います){Style.RESET_ALL}")
        translated = prompt_with_style

    print(f"\n{Fore.CYAN}--- 画像生成中 ---{Style.RESET_ALL}")
    encoded_prompt = urllib.parse.quote_plus(translated)
    safe = "true" if model == "flux" else "false"
    api_url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        f"?model={model}&width={width}&height={height}&seed={seed}&nologo=true&safe={safe}"
    )

    try:
        res = requests.get(api_url, timeout=40)
        res.raise_for_status()
        with open(output_filename, "wb") as f:
            f.write(res.content)
        print(f"{Fore.GREEN}◎ 画像生成成功: {output_filename} を保存しました{Style.RESET_ALL}")
    except Exception as e:
        if isinstance(e, requests.exceptions.HTTPError) and hasattr(e, "response") and e.response is not None:
            if e.response.status_code == 502:
                print(f"{Fore.RED}画像生成APIサーバーが落ちています。あとでもう一度試してください{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}× 画像生成失敗: HTTP {e.response.status_code}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}× 画像生成失敗: {str(e)}{Style.RESET_ALL}")

if __name__ == "__main__":
    main()

"""Deterministic offline sentence factory.

This is a fallback for environments without an AI API key. It produces the same
10 categories and 4 labels as the AI prompt, with construction-derived
provisional labels. These labels are *not* human ground truth.
"""

from __future__ import annotations

import random
from typing import Dict, List

from .common import CATEGORIES, CATEGORY_PLAN, normalize_text, utc_now

PEOPLE = ["友達", "家族", "先生", "同僚", "店員さん", "お母さん", "お父さん", "恋人", "後輩", "先輩"]

POS_EVENTS = [
    "テストに合格した", "仕事が早く終わった", "プレゼントをもらった", "美味しいごはんを食べた",
    "散歩に出かけた", "映画を観た", "本を読んだ", "音楽を聴いた", "目標を達成した",
    "手紙をもらった", "花が咲いた", "空がきれいだった", "電車が空いていた",
    "欲しかった本が見つかった", "カフェでゆっくりできた", "好きな曲を聴けた",
    "家族と電話できた", "部屋がきれいになった", "朝早く起きられた", "新しいことを始めた",
]
POS_EVENTS_PERSON = [
    "映画を観た", "ごはんを食べた", "散歩に出かけた", "たくさん話した", "買い物をした",
    "音楽を聴いた", "公園を歩いた", "写真を撮った", "ゲームをした", "旅行の計画を立てた",
]
POS_EMOTIONS = [
    "嬉しい", "楽しい", "幸せ", "安心した", "元気が出た", "心が温かくなった",
    "最高の気分だ", "感謝している", "希望が持てた", "誇らしい", "すっきりした",
    "わくわくした", "ありがたい", "とてもいい気分だ", "笑顔になった", "充実している",
]
POS_QUOTES = [
    "ありがとう", "おめでとう", "よく頑張ったね", "助かったよ", "すごいね",
    "大好きだよ", "さすがだね", "うれしいよ", "ありがとうございます", "頼りになるね",
]

NEG_EVENTS = [
    "財布を落とした", "電車が遅れた", "仕事でミスをした", "雨に降られた",
    "テストで赤点を取った", "寝坊した", "約束をドタキャンされた", "パソコンが壊れた",
    "道に迷った", "締め切りに間に合わなかった", "体調を崩した", "嫌なことを言われた",
    "行列に並んで疲れた", "スマホの充電が切れた", "予定が全部つぶれた",
    "大事なものをなくした", "メールの返信が来ない", "部屋が散らかった",
    "苦手な作業が残っている", "一日中雨だった",
]
NEG_EVENTS_PERSON = [
    "友達と喧嘩した", "上司に怒られた", "店員さんに冷たくされた", "後輩に無視された",
    "家族と口論になった", "約束をすっぽかされた", "陰口を言われた", "誤解された",
    "注意ばかりされた", "ひとりで残された",
]
NEG_EMOTIONS = [
    "悲しい", "つらい", "悔しい", "腹が立つ", "不安だ", "がっかりした", "しんどい",
    "最悪だ", "落ち込んだ", "憂鬱だ", "嫌になった", "疲れた", "泣きたくなった",
    "気分が沈んだ", "やりきれない", "心が痛い",
]

POS_NOUNS = ["幸せ", "安心", "元気", "好き", "最高", "楽しみ", "感謝", "希望", "自信", "余裕"]
POS_ADJS = ["嬉しい", "楽しい", "ありがたい", "誇らしい", "面白い", "美しい", "優しい"]
NEG_NOUNS = ["不安", "悲しみ", "孤独", "恐怖", "ストレス", "後悔", "怒り", "疲れ", "心配", "絶望"]
NEG_ADJS = ["悲しい", "つらい", "悔しい", "怖い", "寂しい", "しんどい", "苦しい"]

POS_CONTRAST = [
    "疲れたけど、楽しかった",
    "雨だったけど、気分はよかった",
    "不安だったけれど、今は安心している",
    "忙しかったものの、充実していた",
    "失敗したけど、いい経験になった",
    "眠かったけど、楽しい一日だった",
    "緊張したけど、無事に終わってほっとした",
    "迷ったけど、自分の道を選べてよかった",
    "つらかったけど、友達が支えてくれた",
    "残業だったけど、目標を達成できた",
    "泣きたかったけど、最後は笑えた",
    "準備は大変だったけど、本番はうまくいった",
    "心配だったけど、結果は問題なかった",
    "遠回りしたけど、きれいな景色を見られた",
    "うまく話せなかったけど、気持ちは伝わった",
    "最初は嫌だったけど、やってみたら楽しかった",
    "体調は万全じゃなかったけど、最後まで走れた",
    "別れは寂しかったけど、いい思い出ができた",
    "忙しい日々だけど、好きなことも続けている",
    "小さな一歩だけど、前には進んでいる",
]
NEG_CONTRAST = [
    "楽しかったけど、疲れた",
    "合格したけど、不安が残る",
    "褒められたけど、嫌な気持ちになった",
    "いい天気だったけれど、気分は沈んでいた",
    "成功したものの、むなしさが残った",
    "笑っていたけど、本当は悲しかった",
    "期待していたけど、がっかりした",
    "うまくいったけど、疲れが取れない",
    "ありがとうと言われたけど、素直に喜べなかった",
    "安心したけど、まだ怖い",
    "前向きになろうとしたけど、落ち込んだ",
    "友達と会えたけど、帰りは寂しかった",
    "褒め言葉をもらったけど、皮肉に聞こえた",
    "目標を達成したけど、達成感がない",
    "休んだのに、疲れが残っている",
    "話し合ったけど、分かり合えなかった",
    "きれいな景色だったけど、心が痛んだ",
    "応援してもらったけど、プレッシャーになった",
    "笑顔で送り出したけど、本当は泣きたかった",
    "いい知らせだったけど、複雑な気持ちだ",
]

SARCASM_CORES = [
    "「最高だね」と言われた。皮肉にしか聞こえなかった",
    "完璧な対応、本当にありがとう。棒読みで言われたけど",
    "「すごいね」と褒められた。嫌味だった",
    "神対応だって。裏では笑われていた",
    "「さすがだね」と言われた。皮肉だと分かった",
    "「助かったよ」って。棒読みで言われた",
    "「完璧だね」と笑われた",
    "「よくできました」と嫌みったらしく言われた",
    "「おめでとう」と苦笑いされた",
    "「ありがとう」と冷たい声で言われた",
    "「最高だね」と笑いながら言われた",
    "「完璧だね」とため息まじりに言われた",
    "「すごいね」と目も合わせずに言われた",
    "「さすがだね」と鼻で笑われた",
    "「神対応」と陰で呼ばれているらしい",
    "「完璧な仕事」と聞こえよがしに言われた",
    "「大好きだよ」と冗談めかして言われた",
    "「君ならできるよ」と、半分あきれながら言われた",
    "「立派だね」と、ため息をついて言われた",
    "「感謝してるよ」と、書類を投げながら言われた",
    "「楽しかったね」と、無表情で言われた",
    "「また来てね」と、早く帰れという顔で言われた",
    "「君のおかげだよ」と、責任を押し付けられた",
    "「大成功だね」と、失敗を笑われた",
    "「さすがプロだね」と、皮肉を込めて言われた",
    "「完璧な説明」と、聞こえよがしに褒められた",
    "「いいね」と、鼻で笑われた",
    "「お疲れさま」と、冷たく言い捨てられた",
    "「頼りにしてるよ」と、丸投げされた",
    "「君はすごいね」と、遠回しに嫌われた",
]

POS_SLANG = ["エモい", "尊い", "神対応", "優勝", "うまい", "最高", "サイコー", "ナイス", "映える", "推せる", "刺さる", "沸いた"]
NEG_SLANG = ["きもい", "うざい", "だるい", "しんどい", "クソゲー", "地雷", "炎上", "ドン引き", "萎えた", "カス", "むかつく", "ぼったくり"]
POS_SLANG_CONTEXT = ["ライブが最高だった", "推しが新曲を出した", "テストでいい点を取った", "ご飯がおいしかった", "友達と遊んだ", "新しい服を買った", "映画が面白かった", "ゲームで勝った"]
NEG_SLANG_CONTEXT = ["電車が遅れた", "仕事でミスした", "雨に降られた", "行列に並んだ", "充電が切れた", "財布を落とした", "ネットがつながらない", "予定がつぶれた"]

DAILY_POSITIVE = [
    "同僚がコーヒーをくれた。ちょっと嬉しい",
    "昼休みに散歩した。気分がよかった",
    "家族と電話した。安心した",
    "席が空いていて助かった",
    "話しかけられて嬉しかった",
    "今日は早く帰れた。うれしい",
    "好きなパンが買えた。ラッキー",
    "天気がよくて気持ちよかった",
    "友達からメッセージが来た。うれしい",
    "仕事がスムーズに進んだ。よかった",
    "おいしいコーヒーが飲めて満足",
    "小さな親切をもらって温かい気持ちになった",
    "予定どおりに終わってほっとした",
    "新しい靴が履けて気分が上がった",
    "夕飯がおいしくできた。満足",
]
DAILY_NEGATIVE = [
    "バスが10分遅れた。少しイライラした",
    "昼ごはんが冷めていた。残念",
    "仕事が長引いた。疲れた",
    "傘を忘れた。最悪だ",
    "会議が延びてしんどい",
    "隣の席の人がうるさかった",
    "メールの返信が来なくて不安",
    "寝不足で頭が痛い",
    "電車が混んでいて疲れた",
    "予定が急に変わって困った",
    "スマホの調子が悪くてストレス",
    "楽しみにしていた店が休みだった。がっかり",
    "仕事で小さなミスをした。悔しい",
    "雨で靴が濡れた。嫌な気分",
    "待ち時間が長くて退屈だった",
]

COMPLEX_CORES = [
    "合格して嬉しいけど、これからが不安",
    "引っ越して寂しいけど、新しい生活が楽しみ",
    "褒められて嬉しいのに、なぜか悲しい",
    "安心したけど、まだ胸がざわざわする",
    "好きだけど、離れたい",
    "ありがとうと言われたのに、涙が出た",
    "楽しかったのに、帰り道はひとりで寂しかった",
    "会えて嬉しい。でも、もう会えないと思うとつらい",
    "合格した。うれしい。でも、本当にこれでよかったのか",
    "笑っていた。心は泣いていた",
    "幸せなはずなのに、不安が消えない",
    "感謝している。同時に、少し恨めしい",
    "やり遂げた達成感と、燃え尽きた感じが混ざっている",
    "期待と怖さが半々",
    "うれしいような、さびしいような",
    "好きな人に会えたのに、帰りは泣きたくなった",
    "仕事は順調なのに、家に帰ると空虚だ",
    "褒められて嬉しいけど、期待に応えられるか怖い",
    "大切な人を失って悲しい。でも、感謝もしている",
    "自由になれて嬉しい。でも、少し怖い",
    "夢がかなったのに、不思議と落ち着かない",
    "みんなと笑っていたのに、ひとりになると涙が出る",
    "安心したいのに、不安のほうが大きい",
    "このままでいいのか、変わるべきか迷っている",
    "嬉しさと後悔が同時に来た",
]

CONTEXT_CORES = [
    "「大丈夫」って言われた。本当に大丈夫なのかは分からない",
    "これ、褒めてる？ けなしてる？",
    "相手の表情次第で意味が変わる",
    "「すごいね」は、文脈によって嫌味にもなる",
    "この一言、喜んでいいのかな",
    "既読無視された。忙しいだけかもしれない",
    "「またね」は、また会えるという意味？",
    "上司の「よくやってる」は、本当に褒めているのか",
    "笑っているけど、怒っているようにも見える",
    "「お疲れさま」は、ねぎらい？ それとも帰れという合図？",
    "この沈黙は、同意？ それとも無関心？",
    "「上手だね」と言われた。社交辞令かもしれない",
    "褒め言葉なのに、ちょっと引っかかる",
    "断ったほうがいいのか、誘いに乗るべきか",
    "この場面では、ありがとうで合っているのだろうか",
    "相手が笑った。喜んでいるのか、嘲笑っているのか",
    "「大丈夫だよ」は、本当にそうなのか",
    "この返事、ポジティブに取っていい？",
    "まだ好きなのか、ただの執着なのか",
    "これは冗談？ 本気？",
    "「また連絡する」は、本当に連絡が来るのか",
    "その言葉、私にだけ違う意味で聞こえた",
    "周りが笑っているから、笑っておいた",
    "感謝すべき場面なのに、素直に喜べない",
    "この違和感は、気のせいだろうか",
]

NEUTRAL_TIMES = ["6時", "6時半", "7時", "7時15分", "8時", "9時", "10時", "11時", "12時", "13時", "14時", "15時", "16時", "17時", "18時", "19時", "20時", "21時", "22時", "23時"]
NEUTRAL_PLACES = ["駅", "スーパー", "コンビニ", "図書館", "公園", "郵便局", "銀行", "病院", "会社", "学校", "カフェ", "本屋", "クリーニング屋", "役所", "駅前"]
NEUTRAL_FOODS = ["おにぎり", "パン", "そば", "うどん", "カレー", "サラダ", "弁当", "味噌汁", "卵焼き", "りんご", "バナナ", "ヨーグルト", "コーヒー", "お茶", "水"]
NEUTRAL_ITEMS = ["牛乳", "卵", "パン", "ティッシュ", "洗剤", "電池", "ノート", "ペン", "封筒", "切手", "ごみ袋", "スポンジ", "シャンプー", "米", "野菜"]
NEUTRAL_CHORES = ["洗濯", "掃除", "皿洗い", "布団干し", "買い物", "ごみ出し", "部屋の片付け", "靴磨き", "アイロンがけ", "庭の水やり"]
NEUTRAL_WEATHER = ["晴れ", "曇り", "小雨", "雨", "雪", "晴れ時々曇り", "風が強い", "霧", "雷", "蒸し暑い"]
NEUTRAL_TRANSPORT = ["電車", "バス", "地下鉄", "自転車", "新幹線", "タクシー", "飛行機", "モノレール"]
NEUTRAL_ACTIVITIES = ["会議", "授業", "仕事", "打ち合わせ", "研修", "面接", "病院の予約", "歯医者", "美容院", "役所の手続き"]
NEUTRAL_COUNTS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]


CONTEXT_PREFIXES = [
    "今日の昼ごろ、",
    "仕事の合間に、",
    "帰り道で、",
    "家族と話していて、",
    "少し考えた末に、",
    "朝からいろいろあって、",
    "予定を終えてから、",
    "ひとりで過ごしていて、",
    "友達からの連絡を受けて、",
    "週の終わりに、",
]

REFLECTIONS = {
    "positive": [
        "そう考えると、少し気持ちが軽くなった。",
        "この気持ちを大切にしたいと思った。",
        "思い返すと、いい一日だった。",
        "また同じような時間を持ちたい。",
    ],
    "negative": [
        "そのことがしばらく頭から離れなかった。",
        "気分が晴れないまま一日が終わった。",
        "どう受け止めればいいのか分からない。",
        "思い出すたびに少しつらくなる。",
    ],
    "neutral": [
        "特にそれ以上のことはない。",
        "予定どおりに進んだ。",
        "その後はいつもどおり過ごした。",
        "記録しておくだけにしておく。",
    ],
    "ambiguous": [
        "自分でもうまく説明できない。",
        "答えはまだ出ていない。",
        "言葉にするのが難しい。",
        "気持ちの整理がつかない。",
    ],
}

LENGTH_WEIGHTS = [("short", 0.35), ("medium", 0.35), ("long", 0.30)]


class OfflineGenerator:
    def __init__(self, seed: int = 20261212) -> None:
        self.rng = random.Random(seed)
        self.seen: set[str] = set()
        self.neutral_counter = 0

    def generate(self) -> List[dict]:
        records: List[dict] = []
        for category, plan in CATEGORY_PLAN.items():
            for label, count in plan.items():
                for _ in range(count):
                    records.append(self._make_record(category, label))
        self.rng.shuffle(records)
        for index, record in enumerate(records, 1):
            record["id"] = f"off-{index:06d}"
        return records

    def _make_record(self, category: str, label: str) -> dict:
        for _ in range(50000):
            text, template_id = self._compose(category, label)
            text = self._vary_length(text, label)
            key = normalize_text(text)
            if key not in self.seen:
                self.seen.add(key)
                return {
                    "id": "",
                    "text": text,
                    "category": category,
                    "category_ja": CATEGORIES[category],
                    "provisional_label": label,
                    "provisional_label_source": "construction",
                    "human_label": None,
                    "review_status": "unreviewed",
                    "tone": self._tone(category),
                    "length": self._length(text),
                    "source": "offline-template",
                    "model": "template-v1",
                    "prompt_version": "offline-v2",
                    "template_id": template_id,
                    "generated_at": utc_now(),
                    "notes": "Offline construction; provisional label is not human ground truth.",
                }
        raise RuntimeError(f"could not generate a unique sentence for {category}/{label}")

    def _vary_length(self, text: str, label: str) -> str:
        styles = [name for name, _ in LENGTH_WEIGHTS]
        weights = [weight for _, weight in LENGTH_WEIGHTS]
        style = self.rng.choices(styles, weights=weights, k=1)[0]
        if style == "short":
            return text
        prefix = self._choose(CONTEXT_PREFIXES)
        if style == "medium":
            return self._sentence(prefix + text)
        reflection = self._choose(REFLECTIONS[label])
        recollection = "しばらくしてから、その日のことを思い出していた。"
        return self._sentence(prefix + text + recollection + reflection)

    def _choose(self, values: List[str]) -> str:
        return self.rng.choice(values)

    @staticmethod
    def _sentence(body: str) -> str:
        body = body.strip()
        if not body.endswith(("。", "！", "？", "!", "?")):
            body += "。"
        return body

    def _compose(self, category: str, label: str) -> tuple[str, str]:
        if category == "positive_expression":
            return self._positive()
        if category == "negative_expression":
            return self._negative()
        if category == "negation":
            return self._negation(label)
        if category == "contrast":
            return self._contrast(label)
        if category == "sarcasm":
            return self._sarcasm()
        if category == "slang":
            return self._slang(label)
        if category == "daily_conversation":
            return self._daily(label)
        if category == "complex_emotion":
            return self._complex()
        if category == "context_dependent":
            return self._context()
        if category == "neutral":
            return self._neutral()
        raise ValueError(category)

    def _positive(self) -> tuple[str, str]:
        template = self.rng.randrange(12)
        event = self._choose(POS_EVENTS)
        event_person = self._choose(POS_EVENTS_PERSON)
        person = self._choose(PEOPLE)
        emotion = self._choose(POS_EMOTIONS)
        emotion2 = self._choose(POS_EMOTIONS)
        quote = self._choose(POS_QUOTES)
        options = [
            f"{event}。{emotion}。",
            f"今日は{event}。{emotion}。",
            f"{person}と{event_person}。{emotion}。",
            f"{person}が「{quote}」と言ってくれて、{emotion}。",
            f"{event}ので、{emotion}。",
            f"{event}。{emotion}し、{emotion2}。",
            f"正直、{emotion}。{event}から。",
            f"{event}って、{emotion}ね。",
            f"「{quote}」と言われて、{emotion}。",
            f"{person}に会えて、{emotion}。",
            f"{event}。そんな日は、{emotion}。",
            f"今日は{event_person}。{emotion}。",
        ]
        return self._sentence(options[template]), f"positive-{template + 1:02d}"

    def _negative(self) -> tuple[str, str]:
        template = self.rng.randrange(12)
        event = self._choose(NEG_EVENTS)
        event_person = self._choose(NEG_EVENTS_PERSON)
        person = self._choose(PEOPLE)
        emotion = self._choose(NEG_EMOTIONS)
        emotion2 = self._choose(NEG_EMOTIONS)
        options = [
            f"{event}。{emotion}。",
            f"今日は{event}。{emotion}。",
            f"{person}と{event_person}。{emotion}。",
            f"{person}に「ひどいね」と言われて、{emotion}。",
            f"{event}せいで、{emotion}。",
            f"{event}。{emotion}し、{emotion2}。",
            f"正直、{emotion}。{event}から。",
            f"{event}って、{emotion}。",
            f"「もう無理」と言われて、{emotion}。",
            f"{person}に冷たくされて、{emotion}。",
            f"{event}。そんな日は、{emotion}。",
            f"今日は{event_person}。{emotion}。",
        ]
        return self._sentence(options[template]), f"negative-{template + 1:02d}"

    def _negation(self, label: str) -> tuple[str, str]:
        if label == "positive":
            noun = self._choose(NEG_NOUNS)
            adj = self._choose(NEG_ADJS)
            options = [
                f"別に{noun}じゃない。",
                f"{noun}とは思わない。",
                f"{noun}なんてことはない。",
                f"そんなに{adj}わけじゃない。",
                f"{adj}と感じることはなかった。",
                f"今日は{noun}な日じゃなかった。",
                f"{adj}わけではない。",
                f"正直、{noun}とは言えない。",
            ]
            index = self.rng.randrange(len(options))
            return options[index], f"negation-positive-{index + 1:02d}"

        noun = self._choose(POS_NOUNS)
        adj = self._choose(POS_ADJS)
        options = [
            f"{noun}わけじゃない。",
            f"{noun}とは思わない。",
            f"別に{noun}ってわけでもない。",
            f"{adj}なんて感じない。",
            f"今日は{noun}とは言えない。",
            f"{adj}ような気分にはなれない。",
            f"別に{noun}じゃない。",
            f"{noun}ほどでもない。",
        ]
        index = self.rng.randrange(len(options))
        return options[index], f"negation-negative-{index + 1:02d}"

    def _contrast(self, label: str) -> tuple[str, str]:
        cores = POS_CONTRAST if label == "positive" else NEG_CONTRAST
        core = self._choose(cores)
        frames = [
            (f"{core}。", "plain"),
            (f"正直、{core}。", "honest"),
            (f"今日は{core}。", "today"),
            (f"{core}。そう感じた一日だった。", "reflection"),
        ]
        frame, name = self._choose(frames)
        return self._sentence(frame), f"contrast-{label}-{name}"

    def _sarcasm(self) -> tuple[str, str]:
        core = self._choose(SARCASM_CORES)
        frames = [
            (f"{core}。", "plain"),
            (f"今日の出来事。{core}。", "today"),
            (f"正直、{core}。", "honest"),
            (f"{core}。笑うしかない。", "laugh"),
            (f"{core}。疲れる。", "tired"),
        ]
        frame, name = self._choose(frames)
        return self._sentence(frame), f"sarcasm-{name}"

    def _slang(self, label: str) -> tuple[str, str]:
        slang = self._choose(POS_SLANG if label == "positive" else NEG_SLANG)
        context = self._choose(POS_SLANG_CONTEXT if label == "positive" else NEG_SLANG_CONTEXT)
        person = self._choose(PEOPLE)
        frames = [
            (f"{slang}。", "plain"),
            (f"今日は{context}。{slang}。", "today"),
            (f"{person}の対応、{slang}。", "person"),
            (f"正直、{slang}。", "honest"),
            (f"これ、{slang}。", "this"),
        ]
        frame, name = self._choose(frames)
        return self._sentence(frame), f"slang-{label}-{name}"

    def _daily(self, label: str) -> tuple[str, str]:
        if label == "neutral":
            return self._neutral()
        cores = DAILY_POSITIVE if label == "positive" else DAILY_NEGATIVE
        core = self._choose(cores)
        frames = [
            (f"{core}。", "plain"),
            (f"今日は{core}。", "today"),
            (f"正直、{core}。", "honest"),
        ]
        frame, name = self._choose(frames)
        return self._sentence(frame), f"daily-{label}-{name}"

    def _complex(self) -> tuple[str, str]:
        core = self._choose(COMPLEX_CORES)
        frames = [
            (f"{core}。", "plain"),
            (f"正直、{core}。", "honest"),
            (f"今日は{core}。", "today"),
            (f"{core}。うまく言葉にできない。", "words"),
            (f"{core}。自分でもよく分からない。", "unknown"),
        ]
        frame, name = self._choose(frames)
        return self._sentence(frame), f"complex-{name}"

    def _context(self) -> tuple[str, str]:
        core = self._choose(CONTEXT_CORES)
        frames = [
            (f"{core}。", "plain"),
            (f"正直、{core}。", "honest"),
            (f"{core}。答えはまだ出ない。", "answer"),
            (f"{core}。相手によると思う。", "depends"),
            (f"{core}。少し考え込んでしまった。", "thinking"),
        ]
        frame, name = self._choose(frames)
        return self._sentence(frame), f"context-{name}"

    def _neutral(self) -> tuple[str, str]:
        for _ in range(50000):
            self.neutral_counter += 1
            template = self.rng.randrange(14)
            time = self._choose(NEUTRAL_TIMES)
            place = self._choose(NEUTRAL_PLACES)
            food = self._choose(NEUTRAL_FOODS)
            item = self._choose(NEUTRAL_ITEMS)
            chore = self._choose(NEUTRAL_CHORES)
            weather = self._choose(NEUTRAL_WEATHER)
            transport = self._choose(NEUTRAL_TRANSPORT)
            activity = self._choose(NEUTRAL_ACTIVITIES)
            count = self._choose(NEUTRAL_COUNTS)
            options = [
                f"{time}に起きた。",
                f"{place}に行った。",
                f"{food}を食べた。",
                f"{item}を買った。",
                f"{chore}をした。",
                f"天気は{weather}。",
                f"{transport}に乗った。",
                f"{time}から{activity}。",
                f"{item}を{count}個用意した。",
                f"{place}で待ち合わせた。",
                f"{time}に{place}へ向かう。",
                f"{activity}は{time}から。",
                f"{food}と{item}を買った。",
                f"{chore}のあと、{activity}。",
            ]
            text = options[template]
            if normalize_text(text) not in self.seen:
                return self._sentence(text), f"neutral-{template + 1:02d}"
        raise RuntimeError("could not generate a unique neutral sentence")

    def _tone(self, category: str) -> str:
        choices = {
            "positive_expression": ["emotional", "casual", "polite"],
            "negative_expression": ["emotional", "casual", "polite"],
            "negation": ["casual", "polite", "neutral"],
            "contrast": ["emotional", "casual", "polite"],
            "sarcasm": ["sarcastic", "casual"],
            "slang": ["slang", "casual"],
            "daily_conversation": ["casual", "polite", "neutral"],
            "complex_emotion": ["emotional", "casual"],
            "context_dependent": ["neutral", "casual"],
            "neutral": ["neutral", "polite"],
        }
        return self._choose(choices[category])

    @staticmethod
    def _length(text: str) -> str:
        if len(text) <= 25:
            return "short"
        if len(text) <= 60:
            return "medium"
        return "long"

/* Course manifest only. Lesson content is fetched on demand; phonics stays public. */
const LESSONS = [
  {
    "id": "greet1",
    "number": 1,
    "title": "第1课 · 用英语问候",
    "name": "用英语问候",
    "titleEn": "Greetings in English",
    "pageCount": 24,
    "itemCount": 15,
    "data": "courses/greet1.json",
    "download": "docs/第一课-Greetings-in-English.pptx",
    "downloadBytes": 5449337,
    "sourceUrl": "https://docs.google.com/presentation/d/1ygXKWyIgX1t87YAHoEHa-Nndyb_LTadJgv3U0H5pCzU/edit",
    "sourceSha256": "0fc35fb8af022ed95961baaad0ffa8ceb4a5dc23190dd7c34d3bc9a35e6596d3"
  },
  {
    "id": "weather2",
    "number": 2,
    "title": "第2课 · 天气",
    "name": "天气",
    "titleEn": "Weather",
    "pageCount": 42,
    "itemCount": 35,
    "data": "courses/weather2.json",
    "download": "docs/weather2.pptx",
    "downloadBytes": 16069102,
    "sourceUrl": "https://docs.google.com/presentation/d/1oUf3ZDjCO3F8Rvo-9QBFBb_si62j12JXdaDDRf7QhSI/edit",
    "sourceSha256": "77d0ff77449208ce7490719c74ce57d4d2ed257c60cb65abdab0f8a451a6540d"
  },
  {
    "id": "routine3",
    "number": 3,
    "title": "第3课 · 日常作息",
    "name": "日常作息",
    "titleEn": "Daily Routine",
    "pageCount": 44,
    "itemCount": 43,
    "data": "courses/routine3.json",
    "download": "docs/routine3.pptx",
    "downloadBytes": 9647044,
    "sourceUrl": "https://docs.google.com/presentation/d/1ggOJ7Eb-sWdarQopd0i5rF9G_oMc0QLw/edit",
    "sourceSha256": "c59cfdacd3a7ee7bcf765e818f926f417f990538e92d79b0e715d2b37fbdcfb5"
  },
  {
    "id": "furniture4",
    "number": 4,
    "title": "第4课 · 家具",
    "name": "家具",
    "titleEn": "Furniture",
    "pageCount": 31,
    "itemCount": 33,
    "data": "courses/furniture4.json",
    "download": "docs/furniture4.pptx",
    "downloadBytes": 25491477,
    "sourceUrl": "https://docs.google.com/presentation/d/1FoURtS9ijPaHdUpp2kM1yTFyFL8c7gA_/edit",
    "sourceSha256": "4f31ac388efcd8d422f7a5187f5a74d74ada2d17ea258c2240118da4bc75de65"
  },
  {
    "id": "summer5",
    "number": 5,
    "title": "第5课 · 暑期活动",
    "name": "暑期活动",
    "titleEn": "Summer Activities",
    "pageCount": 28,
    "itemCount": 40,
    "data": "courses/summer5.json",
    "download": "docs/summer5.pptx",
    "downloadBytes": 22236806,
    "sourceUrl": "https://docs.google.com/presentation/d/1CxpWY1rjz3yTnfAZVUaJrvdDOR8ALw64/edit",
    "sourceSha256": "36665d0c0d336da9c9006a87a8586ff970b460f2de340139b9ccda67778b2891"
  },
  {
    "id": "table6",
    "number": 6,
    "title": "第6课 · 餐桌礼仪与餐具",
    "name": "餐桌礼仪与餐具",
    "titleEn": "Table Manners / Tableware",
    "pageCount": 33,
    "itemCount": 32,
    "data": "courses/table6.json",
    "download": "docs/table6.pptx",
    "downloadBytes": 9562573,
    "sourceUrl": "https://docs.google.com/presentation/d/1FQOSxkzNLVu3Vw6cReWx6vyDprcFtVVG/edit",
    "sourceSha256": "bef3f6ab34cf694da99aac7c5120c0392a65aed950a02f39db41d2c1b471338a"
  },
  {
    "id": "directions7",
    "number": 7,
    "title": "第7课 · 方向与地图",
    "name": "方向与地图",
    "titleEn": "Directions & Maps",
    "pageCount": 41,
    "itemCount": 38,
    "data": "courses/directions7.json",
    "download": "docs/directions7.pptx",
    "downloadBytes": 12302449,
    "sourceUrl": "https://docs.google.com/presentation/d/1vPoh1aUluPR4zBW2_NZcvp_Pa2DLW9Ep/edit",
    "sourceSha256": "46618b02cf10b5dd9b879c68d62a33eb5d3bfe56d9babd97448fff549161f452"
  },
  {
    "id": "transport8",
    "number": 8,
    "title": "第8课 · 交通出行",
    "name": "交通出行",
    "titleEn": "Transportation",
    "pageCount": 38,
    "itemCount": 36,
    "data": "courses/transport8.json",
    "download": "docs/transport8.pptx",
    "downloadBytes": 10197038,
    "sourceUrl": "https://docs.google.com/presentation/d/1ZkWED6je-kKwUsolBbB9OrQZjg_7lJt9/edit",
    "sourceSha256": "ed01afb8fa98320e0f9b6d42c0fd213339a42e21dda7675f3226937b955912d0"
  }
];
const SOUND_GROUPS = [
  {
    "name": "长“衣” /iː/ ↔ 短“衣” /ɪ/",
    "tip": "长音 /iː/ 嘴角拉开、声音拖长；短音 /ɪ/ 短促、放松。",
    "pairs": [
      {
        "a": "seat",
        "b": "sit",
        "az": "座位",
        "bz": "坐",
        "ah": "西ː特",
        "bh": "西特（短）"
      },
      {
        "a": "sheep",
        "b": "ship",
        "az": "绵羊",
        "bz": "船",
        "ah": "西ː普",
        "bh": "西普（短）"
      },
      {
        "a": "eat",
        "b": "it",
        "az": "吃",
        "bz": "它",
        "ah": "衣ː特",
        "bh": "伊特（短）"
      },
      {
        "a": "leave",
        "b": "live",
        "az": "离开",
        "bz": "住、生活",
        "ah": "利ː夫",
        "bh": "利夫（短）"
      }
    ]
  },
  {
    "name": "小嘴“哎” /e/ ↔ 大嘴“哎” /æ/",
    "tip": "/e/ 嘴张小一点（像说“哎”）；/æ/ 嘴要张大，下巴放低。",
    "pairs": [
      {
        "a": "bed",
        "b": "bad",
        "az": "床",
        "bz": "坏的",
        "ah": "拜德（小嘴）",
        "bh": "拜德（大嘴）"
      },
      {
        "a": "pen",
        "b": "pan",
        "az": "钢笔",
        "bz": "平底锅",
        "ah": "喷（小嘴）",
        "bh": "潘（大嘴）"
      },
      {
        "a": "men",
        "b": "man",
        "az": "男人们",
        "bz": "男人",
        "ah": "门（小嘴）",
        "bh": "曼（大嘴）"
      },
      {
        "a": "said",
        "b": "sad",
        "az": "说（过去式）",
        "bz": "难过",
        "ah": "赛德（小嘴）",
        "bh": "赛德（大嘴）"
      }
    ]
  },
  {
    "name": "长“衣” /iː/ ↔ “诶” /eɪ/",
    "tip": "/iː/ 是拖长的“衣”；/eɪ/ 是“诶”，结尾嘴形会滑动。",
    "pairs": [
      {
        "a": "see",
        "b": "say",
        "az": "看见",
        "bz": "说",
        "ah": "西ː",
        "bh": "塞伊"
      },
      {
        "a": "meet",
        "b": "mate",
        "az": "见面",
        "bz": "伙伴",
        "ah": "米ː特",
        "bh": "梅特"
      },
      {
        "a": "feet",
        "b": "fate",
        "az": "脚（复数）",
        "bz": "命运",
        "ah": "菲ː特",
        "bh": "费特"
      },
      {
        "a": "tea",
        "b": "day",
        "az": "茶",
        "bz": "天",
        "ah": "提ː",
        "bh": "得伊"
      }
    ]
  },
  {
    "name": "“啊/呃” /ʌ/ ↔ 大嘴“哎” /æ/",
    "tip": "/ʌ/ 嘴放松（“啊”偏“呃”）；/æ/ 嘴张大、下巴放低。",
    "pairs": [
      {
        "a": "cut",
        "b": "cat",
        "az": "切",
        "bz": "猫",
        "ah": "卡特（放松）",
        "bh": "凯特（大嘴）"
      },
      {
        "a": "cup",
        "b": "cap",
        "az": "杯子",
        "bz": "帽子",
        "ah": "卡普（放松）",
        "bh": "凯普（大嘴）"
      },
      {
        "a": "run",
        "b": "ran",
        "az": "跑",
        "bz": "跑了",
        "ah": "软（放松）",
        "bh": "软（大嘴）"
      },
      {
        "a": "but",
        "b": "bat",
        "az": "但是",
        "bz": "蝙蝠/球棒",
        "ah": "巴特（放松）",
        "bh": "拜特（大嘴）"
      }
    ]
  },
  {
    "name": "短“乌” /ʊ/ ↔ 长“乌” /uː/",
    "tip": "短音 /ʊ/ 短促、嘴唇微圆；长音 /uː/ 嘴唇收紧、声音拖长。",
    "pairs": [
      {
        "a": "full",
        "b": "fool",
        "az": "满的",
        "bz": "傻瓜",
        "ah": "夫尔（短）",
        "bh": "夫ː尔（长）"
      },
      {
        "a": "pull",
        "b": "pool",
        "az": "拉",
        "bz": "游泳池",
        "ah": "普尔（短）",
        "bh": "普ː尔（长）"
      },
      {
        "a": "look",
        "b": "Luke",
        "az": "看",
        "bz": "卢克（人名）",
        "ah": "鲁克（短）",
        "bh": "鲁ː克（长）"
      },
      {
        "a": "good",
        "b": "food",
        "az": "好的",
        "bz": "食物",
        "ah": "古德（短）",
        "bh": "夫ː德（长）"
      }
    ]
  }
];

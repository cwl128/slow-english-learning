"""Curated English teaching rows for the accessible Fall 2026 course snapshots.
Source page order is retained. Original downloads and source text are never edited.
"""
import re

def pairs(text, supplement=False, kind='phrase'):
    rows=[]
    for line in text.strip().splitlines():
        if not line.strip(): continue
        en,zh=line.split('|',1)
        row={'en':en.strip(),'zh':zh.strip(),'kind':kind}
        if supplement: row['translationNote']='网页补充译文'
        rows.append(row)
    return rows

def content(stem, source_pages):
    out={}
    def add(page, text, supplement=False, kind='phrase'):
        out.setdefault(page,[]).extend(pairs(text,supplement,kind))
    if stem=='airport':
        data=[
          ('Airport','机场','I arrived at the airport early.','我很早就到了机场。'),
          ('Terminal','航站楼','Which terminal is my flight in?','我的航班在哪个航站楼？'),
          ('Check-in counter','值机柜台；办理登机柜台','Where is the check-in counter?','值机柜台在哪里？'),
          ('Arrivals','到达区','The arrivals area is downstairs.','到达区在楼下。'),
          ('Departures','出发区','The departures area is on the second floor.','出发区在二楼。'),
          ('Gate','登机口','My flight leaves from Gate 25.','我的航班从25号登机口出发。'),
          ('Baggage claim','行李提取处','Where is the baggage claim?','行李提取处在哪里？'),
          ('Connecting flights','转机航班；联程航班','I have a connecting flight in Chicago.','我要在芝加哥转机。'),
          ('Delayed','延误的','My flight is delayed.','我的航班延误了。'),
          ('Cancelled','被取消的','The flight was cancelled because of bad weather.','航班因为天气不好而被取消了。'),
          ('Security','安检；安全检查','We need to go through security.','我们需要通过安检。'),
          ('Customs','海关','We went through customs after getting our luggage.','我们拿到行李后通过了海关。'),
          ('Immigration','入境检查；移民局','We waited in line at immigration.','我们在入境检查处排队。')]
        for p,(word,zh,en,cn) in enumerate(data,3):add(p,word+'|'+zh+'\n'+en+'|'+cn)
        dialogues={44:'''Airline Employee: Good morning. May I see your passport and ticket, please?|早上好。请给我看一下您的护照和机票，好吗？
Passenger: Sure. Here you are.|当然。给您。
Airline Employee: Thank you. Are you checking any luggage?|谢谢。您要托运行李吗？
Passenger: Yes, I have one suitcase.|是的，我有一个行李箱。
Airline Employee: Okay. Do you have a carry-on bag?|好的。您有随身行李包吗？
Passenger: Yes, I do.|是的，有。
Airline Employee: Would you like a window seat or an aisle seat?|您想要靠窗还是靠过道的座位？
Passenger: A window seat, please.|请给我靠窗的座位。
Airline Employee: No problem. Your flight leaves from Gate 24. Boarding starts at 9:30 and the flight departs at 10:15.|没问题。您的航班从24号登机口出发，9:30开始登机，10:15起飞。
Passenger: Thank you for your help.|谢谢您的帮助。''',45:'''Passenger: Excuse me, could you help me?|打扰一下，您能帮帮我吗？
Airport Employee: Of course. What do you need?|当然。您需要什么帮助？
Passenger: I'm looking for Gate 18.|我在找18号登机口。
Airport Employee: Go straight down this hallway and turn left.|沿这条走廊直走，然后左转。
Passenger: Is it far from here?|离这里远吗？
Airport Employee: No, it's about a five-minute walk.|不远，大约走五分钟。
Passenger: Do I need to go upstairs?|我需要上楼吗？
Airport Employee: No. Just stay on this floor.|不用，就在这一层。
Passenger: Thank you very much.|非常感谢。
Airport Employee: You're welcome. Have a nice flight!|不客气。祝您旅途愉快！''',46:'''Passenger: Excuse me, my suitcase didn't arrive.|打扰一下，我的行李箱没有到。
Airport Employee: I'm sorry to hear that. What does your suitcase look like?|很抱歉听到这个消息。您的行李箱是什么样子的？
Passenger: It's a large black suitcase.|是一个黑色的大行李箱。
Airport Employee: Do you have your baggage claim ticket?|您有行李领取凭证吗？
Passenger: Yes, here it is.|有，在这里。
Airport Employee: Thank you. Could you tell me your name?|谢谢。能告诉我您的姓名吗？
Passenger: My name is Mrs. Chen.|我姓陈。
Airport Employee: Let me check the system.|让我查一下系统。
Passenger: Okay.|好的。
Airport Employee: It looks like your suitcase is still in New York.|看起来您的行李箱还在纽约。
Passenger: Oh no! When will I get it?|糟糕！我什么时候能拿到？
Airport Employee: We will deliver it to your hotel when it arrives.|行李箱到达后，我们会送到您的酒店。
Passenger: Thank you. What should I do now?|谢谢。我现在应该做什么？
Airport Employee: Please fill out this form.|请填写这张表。'''}
        for page,text in dialogues.items():
            add(page,text,True,'dialogue')
            for row in out[page]:
                speaker,body=row['en'].split(': ',1);row.update(speaker=speaker,en=body,displayEn=speaker+': '+body,readEn=body)
    elif stem=='restaurant':
        specs={3:'''Waiter / Waitress|服务员
The waiter will take your order.|服务员会来为您点餐。
Manager|经理
I would like to see your manager.|我想见一下你们的经理。
Menu|菜单
Can I have the menu, please?|请给我一份菜单，好吗？''',4:'''Receipt|小票
Would you like your receipt?|您需要小票吗？
Customers|顾客
The customers seem satisfied.|顾客们看起来很满意。
Napkin|餐巾纸
Do you need more napkins?|您还需要餐巾纸吗？''',5:'''Plates|盘子
May I have another plate?|能再给我一个盘子吗？
Forks and knives|刀叉
I need another set of forks and knives.|我还需要一套刀叉。
Check|账单
Can I get the check, please?|请给我结账，好吗？''',6:'''Reservation|预订
I have a reservation for two.|我预订了两个人的座位。
Salt|盐
I need more salt in this dish.|这道菜里我需要再加点盐。
Order|点餐；订单
Are you ready to order?|您准备好点餐了吗？''',8:'''Appetizer|开胃菜
Would you like an appetizer?|您要来一份开胃菜吗？
Main course|主菜
I’ll have the steak as my main course.|我的主菜要牛排。
Sides|配菜
What would you like for your sides?|您的配菜想要什么？''',9:'''Drinks|饮料
Can I have the drink menu?|请给我一份饮品菜单，好吗？
Dessert|甜品
Any recommendations for dessert?|有什么甜品推荐吗？
Alcohol|酒精
Would you like your drink with or without alcohol?|您的饮品想要含酒精还是不含酒精的？''',12:'''Would you like sparkling or still water?|您想要气泡水还是无气泡水？''',13:'''Do you have any recommendations?|你有什么推荐吗？''',14:'''Where is the restroom?|卫生间在哪里？''',15:'''Do you have any allergies?|您有什么过敏吗？
Any allergies I should know?|有我应该知道的过敏吗？''',16:'''I’m ready to order.|我准备好点餐了。''',18:'''Can I get the check, please?|请给我结账。'''}
        for page,text in specs.items():add(page,text,page in [3,4,5,6,8,9])
    elif stem=='present-simple':
        specs={2:'''I drink tea.|我喝茶。
He drinks tea.|他喝茶。''',3:'''Walk|散步；行走
Walks|散步；行走（第三人称单数）
She walks every day.|她每天散步。''',4:'''Go|去
Goes|去（第三人称单数）
Do|做
Does|做（第三人称单数）
She goes to the park.|她去公园。
Watch|观看
Watches|观看（第三人称单数）
She watches TV.|她看电视。''',5:'''Wash|洗
Washes|洗（第三人称单数）
He washes his hands.|他洗手。
Fix|修理
Fixes|修理（第三人称单数）
He fixes his car.|他修他的车。
Success|成功（名词）
Successes|成功的事（名词复数）
She celebrates her successes.|她庆祝自己的成功。''',7:'''Study|学习
Studies|学习（第三人称单数）
He studies English every day.|他每天都学英语。
Fly|飞
Flies|飞（第三人称单数）
He flies to New York every Monday.|他每周一飞往纽约。''',8:'''Worry|担心
Worries|担心（第三人称单数）
He worries about her health.|他担心她的健康。
Carry|提；搬运
Carries|提；搬运（第三人称单数）
He carries a heavy grocery bag.|他提着沉重的购物袋。''',9:'''Buy|买
Buys|买（第三人称单数）
He buys groceries on Saturdays.|他每周六买菜。
Enjoy|享受；喜欢
Enjoys|享受；喜欢（第三人称单数）
She enjoys reading books.|她喜欢读书。''',10:'''Stay|待；停留
Stays|待；停留（第三人称单数）
He stays at home because of the rain.|因为下雨，他待在家里。
Convey|表达；传达
Conveys|表达；传达（第三人称单数）
She conveys her gratitude warmly.|她热情地表达谢意。''',12:'''Have|有
Has|有（第三人称单数）
To have tea|喝茶
I have a cup of tea.|我有一杯茶。
She has a cup of tea.|她有一杯茶。
To have grandchildren|有孙辈
My brother has two grandchildren.|我的兄弟有两个孙辈。''',13:'''Be|是
Is|是（用于he、she、it等）
Am|是（用于I）
Are|是（用于you、we、they等）
To be happy|开心
I am happy.|我很开心。
She is happy.|她很开心。
I am extremely patient.|我非常有耐心。
The doctor is extremely patient.|这位医生非常有耐心。''',14:'''Can|能；会；可以
Must|必须
I can swim.|我会游泳。
He can swim.|他会游泳。
He must take his medication.|他必须服药。''',16:'''Stretch|拉伸
Exercise|锻炼
Worry|担心
Discuss|讨论
Convey|表达
Accomplish|完成''',17:'''Stretches|拉伸（第三人称单数）
Exercises|锻炼（第三人称单数）
Worries|担心（第三人称单数）
Discusses|讨论（第三人称单数）
Conveys|表达（第三人称单数）
Accomplishes|完成（第三人称单数）''',19:'''She walks in the park every morning.|她每天早上在公园里散步。
He watches TV after dinner.|他晚饭后看电视。
My grandson studies English.|我的孙子学习英语。
She has a nice garden.|她有一个漂亮的花园。''',21:'''Dr. Li prepares traditional Chinese tea for all the guests.|李医生为所有客人准备中国传统茶饮。
My neighbor never worries about small problems.|我的邻居从不为小问题担心。
She relaxes by walking her dog in the neighborhood park.|她在附近公园遛狗来放松。
Mr. Zhang accomplishes all his morning errands early.|张先生很早就办完了早上的所有杂事。
She has three grandchildren who live in Shanghai.|她有三个住在上海的孙辈。'''}
        for page,text in specs.items():add(page,text,True)
    elif stem=='future':
        specs={2:'''The simple future tense is used to express things which are anticipated to happen or make predictions.|一般将来时用于表达预期会发生的事情，或进行预测。''',3:'''He will go to Paris next week.|他下周将去巴黎。
He is going to Paris next week.|他下周将去巴黎。
My teacher will retire in a year.|我的老师一年后将退休。
My teacher is going to retire in a year.|我的老师一年后将退休。
They will have a party tomorrow.|他们明天将举办聚会。
They are going to have a party tomorrow.|他们明天将举办聚会。
I will turn 18 soon.|我很快就要满18岁了。
I am going to turn 18 soon.|我很快就要满18岁了。''',5:'''I will finish my homework before 10 p.m. today.|我今天晚上十点前会完成作业。
My mom will make pasta for dinner today.|我妈妈今天晚饭会做意大利面。''',6:'''I am going to go to the gym today.|我今天打算去健身房。
My friends are graduating this year.|我的朋友们今年毕业。''',7:'''I am|我是
You are|你是；你们是
He is|他是
She is|她是
It is|它是
We are|我们是
They are|他们是''',10:'''The shop is not going to open on Saturday.|这家商店周六不打算营业。'''}
        for page,text in specs.items():add(page,text,page!=2)
    elif stem=='hobbies':
        specs={2:'''What do you do for fun?|你平时喜欢做什么？
I like gardening.|我喜欢园艺。
I grow flowers and vegetables.|我种花和蔬菜。
I enjoy walking.|我喜欢散步。
I walk in the park every morning.|我每天早上在公园散步。''',3:'''Reading|阅读
I read novels.|我读小说。
Cooking|烹饪
I try new recipes.|我尝试新的食谱。
Baking|烘焙
I bake bread.|我烤面包。
Watching movies|看电影
I watch comedies.|我看喜剧片。''',4:'''Painting|绘画
I paint landscapes.|我画风景画。
Photography|摄影
I take photos.|我拍照。
Knitting|编织
I knit scarves.|我织围巾。
Playing music|演奏音乐
I play the piano.|我弹钢琴。''',5:'''Gardening|园艺
I grow flowers.|我种花。
Walking|散步
I walk every day.|我每天散步。
Hiking|徒步
I hike on weekends.|我周末去徒步。
Birdwatching|观鸟
I watch birds.|我观鸟。''',6:'''Dancing|跳舞
I love dancing.|我非常喜欢跳舞。
Traveling|旅行
I enjoy traveling.|我喜欢旅行。
Swimming|游泳
I swim twice a week.|我每周游泳两次。
Playing cards|打牌
We play cards together.|我们一起打牌。''',8:'''I like reading.|我喜欢阅读。''',9:'''I enjoy cooking.|我喜欢做饭。''',10:'''I love dancing.|我非常喜欢跳舞。''',11:'''I’m interested in photography.|我对摄影感兴趣。''',12:'''I’m good at baking.|我擅长烘焙。''',13:'''I prefer tea to coffee.|比起咖啡，我更喜欢茶。''',14:'''I like reading.|我喜欢阅读。
I enjoy cooking.|我喜欢做饭。
I love traveling.|我非常喜欢旅行。''',16:'''What do you do for fun?|你平时喜欢做什么？
I like painting.|我喜欢绘画。
What are your hobbies?|你的爱好是什么？
I enjoy gardening.|我喜欢园艺。''',17:'''How often do you do it?|你多久做一次？
Twice a week.|每周两次。
Who do you do it with?|你和谁一起？
With my friends.|和我的朋友们一起。''',18:'''When did you start?|你什么时候开始的？
About five years ago.|大约五年前。
Why do you like it?|你为什么喜欢？
It helps me relax.|它能帮助我放松。''',19:'''Every day|每天
I walk every day.|我每天散步。
Once a week|每周一次
I swim once a week.|我每周游泳一次。
Twice a week|每周两次
I dance twice a week.|我每周跳舞两次。
On weekends|周末
I garden on weekends.|我周末做园艺。''',20:'''Relaxing|让人放松的
It helps me relax.|它能帮助我放松。
Fun|有趣的
It is fun.|这很有趣。
Healthy|有益健康的
It keeps me active.|它让我保持活力。
Social|社交的
I meet new friends.|我认识新朋友。''',24:'''Do you like cooking?|你喜欢做饭吗？
Yes, I do.|是的，我喜欢。
What do you like to cook?|你喜欢做什么菜？
I like making soup.|我喜欢做汤。''',25:'''I enjoy swimming.|我喜欢游泳。
She likes dancing.|她喜欢跳舞。'''}
        for page,text in specs.items():add(page,text,True)
        dialogues={21:'''A: What do you do for fun?|你平时喜欢做什么？
B: I enjoy gardening.|我喜欢园艺。
A: That sounds nice!|听起来不错！
B: How about you?|你呢？
A: I like taking photos.|我喜欢拍照。''',22:'''A: Do you like walking?|你喜欢散步吗？
B: Yes, I do.|是的。
A: How often do you walk?|你多久散步一次？
B: Every morning.|每天早上。
A: That sounds healthy!|听起来很健康！''',23:'''A: Would you like to join me?|你想和我一起吗？
B: What are you doing?|你在做什么？
A: I’m going to the park.|我要去公园。
B: Sure! What time?|好呀！几点？
A: At ten o’clock.|十点。'''}
        for page,text in dialogues.items():
            add(page,text,False,'dialogue')
            for row in out[page]:speaker,body=row['en'].split(': ',1);row.update(speaker=speaker,en=body,readEn=body,displayEn=speaker+': '+body)
    elif stem=='past':
        groups={2:[('cook','cooked','做饭'),('wash','washed','洗'),('watch','watched','观看')],3:[('play','played','玩'),('clean','cleaned','打扫'),('call','called','打电话')],4:[('want','wanted','想要'),('start','started','开始'),('visit','visited','拜访')],5:[('need','needed','需要')],6:[('eat','ate','吃'),('drink','drank','喝'),('sleep','slept','睡'),('do','did','做'),('come','came','来'),('have','had','有'),('know','knew','知道'),('see','saw','看见'),('think','thought','想'),('take','took','拿；乘坐'),('make','made','制作'),('go','went','去'),('stand','stood','站')],7:[('stand','stood','站立'),('understand','understood','理解'),('withstand','withstood','抵挡')],8:[('come','came','来'),('overcome','overcame','克服'),('become','became','变成')],9:[('do','did','做'),('overdo','overdid','做得过头'),('undo','undid','撤销')],10:[('watch','watched','观看'),('cook','cooked','做饭')],11:[('clean','cleaned','打扫'),('walk','walked','行走'),('want','wanted','想要')],12:[('cry','cried','哭'),('study','studied','学习')],14:[('play','played','玩'),('enjoy','enjoyed','享受；喜欢'),('stay','stayed','停留')],15:[('love','loved','爱'),('like','liked','喜欢'),('live','lived','居住')],16:[('stop','stopped','停下'),('plan','planned','计划'),('jog','jogged','慢跑')],21:[('join','joined','加入'),('use','used','使用'),('learn','learned','学习'),('shout','shouted','呼喊')]}
        for page,triples in groups.items():
            for a,b,zh in triples:
                add(page,a+'|'+zh)
                add(22 if page==21 else page,b+'|'+zh+'（过去式）')
        for page,text in {10:'''Yesterday I watched TV at home.|昨天我在家里看了电视。
I cooked yesterday.|我昨天做饭了。''',11:'''I cleaned my house this morning.|我今天早上打扫了房子。
I walked to my office last week.|我上周走去办公室。
I wanted to have a car before.|我以前想拥有一辆车。''',12:'''She cried at the gym.|她在体育馆哭了。
I studied until midnight.|我一直学习到午夜。'''}.items():add(page,text)
        out[13]=[{'en':c+' / '+c.lower(),'readEn':c,'zh':'元音字母 '+c,'speechKey':'letter-name:'+c.lower(),'kind':'letter','assessmentSupported':False} for c in 'AEIOU']

    # Other courses use consistent source layouts; pair their actual text boxes.
    if stem=='shopping':
        for page in [*range(3,8),*range(9,14),*range(15,20),*range(21,31)]:
            raw=source_pages[page-1]['texts'];rows=[]
            for i,t in enumerate(raw):
                if not re.fullmatch(r'Meaning\s+意思',t.strip()):continue
                en=raw[i-1].strip();zh=raw[i+1].strip()
                hint_index=next((j for j in range(i+2,len(raw)) if re.match(r'Pronounce it like',raw[j])),None)
                row={'en':en,'zh':zh,'kind':'vocabulary' if page<21 else 'phrase'}
                if i+2<len(raw) and re.search('[À-ɏ]',raw[i+2]):row['py']=raw[i+2]
                if hint_index is not None and hint_index+1<len(raw):row['hint']=raw[hint_index+1].strip()
                rows.append(row)
            out[page]=rows
    if stem=='doctor':
        for page in range(2,17):
            raw=source_pages[page-1]['texts'];word=raw[2].strip()
            if page==7:word='Pharmacist'
            first=next(t for t in raw[3:] if re.search('[\u4e00-\u9fff]',t));word_zh=strip_pinyin(first)
            sample_index=next(i for i,t in enumerate(raw) if t.startswith('SAMPLE SENTENCE'))
            sentence=raw[sample_index+1];match=re.search(r'["“](.*?)["”]',sentence)
            if match:sentence=match[1]
            sentence=sentence.strip(' "“”')
            sentence_zh=strip_pinyin(next(t for t in raw[sample_index+2:] if re.search('[\u4e00-\u9fff]',t)))
            add(page,word+'|'+word_zh+'\n'+sentence+'|'+sentence_zh)
        for page,text in {17:'''Doctor: Hello! What seems to be the problem today?|您好！您今天哪里不舒服？
Patient: I have a high fever and a bad headache.|我发高烧，而且头痛得厉害。
Doctor: Let me examine you. I will write a prescription for medicine.|让我为您检查一下。我会开一份药方。''',18:'''Customer: Hello, I need to fill this prescription.|您好，我需要按这个处方拿药。
Pharmacist: Here is your medicine. Take it twice a day with water.|这是您的药。每天用水服用两次。
Customer: Thank you! Are there any side effects?|谢谢！有什么副作用吗？
Pharmacist: No, have a great day!|没有，祝您愉快！'''}.items():
            add(page,text,False,'dialogue')
            for row in out[page]:
                speaker,body=row['en'].split(': ',1);row.update(speaker=speaker,en=body,readEn=body,displayEn=speaker+': '+body)
            if page==18:out[page][-1].update(practice=False,readEn='',note='待核对：原对话笼统回答“没有副作用”，不能作为用药建议；保留原文，不列为跟读示范。')
    if stem=='vacation':
        for page in range(3,18):
            raw=source_pages[page-1]['texts'];zh=re.match(r'^[\u4e00-\u9fff]+',raw[0]).group(0)
            word=raw[1].strip();sentence=next(t.strip() for t in raw[2].splitlines() if re.search('[A-Za-z]',t))
            sentence_zh=''.join(t.strip() for t in raw[2].splitlines() if re.search('[\u4e00-\u9fff]',t))
            add(page,word+'|'+zh+'\n'+sentence+'|'+sentence_zh)
            out[page][0]['py']=raw[0][len(zh):].strip()
        out[49]=[{'en':'Thank you everyone!','zh':'课程到此结束，记得复习一下材料。','practice':False,'note':'原页文字位于图片中，已人工核对。'}]
    if stem=='transportation':
        specs={3:'''Take a car|坐车
I will take a car to the hotel.|我会坐车去酒店。''',4:'''Take a bus|乘坐公交车
I always take a bus to the supermarket.|我总是乘公交车去超市。''',5:'''Take a subway|乘坐地铁
Are you going to take a subway?|你要坐地铁吗？''',6:'''Take a train|乘坐火车
We can take a train to New York this weekend.|我们这周末可以坐火车去纽约。''',7:'''Take a taxi|乘坐出租车
Catch a taxi|拦一辆出租车
Should we take a bus or catch a taxi?|我们该坐公交车还是拦一辆出租车？''',8:'''Ride a bike|骑自行车
People often ride bikes if the distance is not too long.|如果距离不是很远，人们经常骑自行车。''',9:'''On foot|步行
Foot|脚
I go to work on foot.|我步行去上班。
Walk|走路
I walk to work.|我步行去上班。''',10:'''Take a boat|坐船
I want to take a boat and look at the scenery.|我想坐船看风景。''',11:'''Take a plane|坐飞机
I am going to take a plane to Boston this week.|我这周要坐飞机去波士顿。
I’m gonna fly to Boston this week.|我这周打算飞往波士顿。''',12:'''Bound|前往某个方向的
This train is bound for New York.|这趟火车开往纽约。''',13:'''Elevator|电梯
My legs hurt, could you tell me where the elevator is?|我的腿疼，你能告诉我电梯在哪吗？''',14:'''Uptown-bound|开往上城方向的
Downtown-bound|开往下城方向的
Inbound|进城方向的
Outbound|出城方向的''',15:'''A car|一辆汽车
The plane|这架飞机
My bike|我的自行车''',16:'''In a car|在汽车里
In the taxi|在出租车里
I can’t stand up in the car.|我不能在车里站起来。''',17:'''On the bus|在公交车上
On a bike|骑在自行车上
I can stand on the bus.|我可以站在公交车上。''',23:'''Where can I take a bus?|我可以在哪里坐公交车？''',25:'''Can we take a subway?|我们能坐地铁吗？''',27:'''Let’s take a boat.|我们坐船吧。'''}
        for page,text in specs.items():add(page,text,page==15)
        for page in [18,19,20]:
            raw='\n'.join(source_pages[page-1]['texts']);rows=[]
            for m in re.finditer(r'(?ms)^(A|B|Commuter):\s*(.*?)(?=^(?:A|B|Commuter):|\Z)',raw):
                speaker=m[1];parts=[t.strip() for t in m[2].splitlines() if t.strip()]
                en=' '.join(t for t in parts if not re.search('[\u4e00-\u9fff]',t));zh=''.join(t for t in parts if re.search('[\u4e00-\u9fff]',t))
                rows.append(dict(en=en,zh=zh,displayEn=speaker+': '+en,readEn=en,speaker=speaker,kind='dialogue'))
            out[page]=rows
    if stem=='food':
        vocab=[('Bread','面包'),('Rice','米饭'),('Eggs','鸡蛋'),('Milk','牛奶'),('Chicken','鸡肉'),('Beef','牛肉'),('Tomatoes','西红柿'),('Apples','苹果'),('Beans','豆子'),('Fish','鱼')]
        out[2]=[{'en':en,'zh':zh,'kind':'vocabulary'} for en,zh in vocab]
        examples={3:'I like bread.|我喜欢面包。',4:'The rice is hot.|米饭是热的。',5:'I cook eggs.|我煮鸡蛋。',6:'Milk is cold.|牛奶是凉的。',7:'We eat chicken.|我们吃鸡肉。',8:'He likes beef.|他喜欢牛肉。',9:'The tomatoes are red.|西红柿是红色的。',10:'She eats an apple.|她吃一个苹果。',11:'Beans are healthy.|豆子有益健康。',12:'I cook fish.|我做鱼。'}
        for page,text in examples.items():
            en,zh=vocab[page-3]
            if page==10:en='Apple'
            add(page,en+'|'+zh+'\n'+text)
        add(17,"""Cats like eating fish.|猫喜欢吃鱼。
I cook fish for dinner.|我晚饭做鱼。
Drink|喝；饮料
I like coffee with milk.|我喜欢加牛奶的咖啡。
With|和；带有
I like rice with sweet potatoes.|我喜欢米饭配红薯。
Brown rice is healthy for you.|糙米对你的健康有益。
Rice, beans, corn, lettuce, tomatoes|米饭、豆子、玉米、生菜、西红柿
Nachos|墨西哥玉米片""",True)
        for page,labels in {13:'Bread|面包\nMilk|牛奶\nRice|米饭',14:'Tomatoes|西红柿\nEggs|鸡蛋',15:'Beans|豆子\nBeef|牛肉',16:'Apples|苹果\nChicken|鸡肉\nFish|鱼'}.items():
            out[page]=pairs(labels)
            for row in out[page]:row.update(practice=False,translationNote='网页图片说明')
        raw=source_pages[18]['texts'];english=re.sub(r'\s+',' ',re.sub(r'/[^/]*?/','',raw[0]));english=english.replace('It is red cow meat.','It is red meat from a cow.')
        ens=re.split(r'(?<=[.!?])\s+',english.strip());zhs=[z.strip()+( '' if z.strip().endswith(('！','？','!','?')) else '。') for z in raw[1].split('。') if z.strip()]
        assert len(ens)==len(zhs),(len(ens),len(zhs))
        out[19]=[{'en':e.strip(),'zh':z.strip(),'kind':'phrase'} for e,z in zip(ens,zhs)]
    return out

def strip_pinyin(s):
    s=re.sub(r'\s*[（(][A-Za-zÀ-ɏ][^\u4e00-\u9fff]*[）)]\s*$','',s.strip())
    s=re.sub(r'[“”"\s]+[A-Za-zÀ-ɏ][^\u4e00-\u9fff]*$','',s).strip()
    return s

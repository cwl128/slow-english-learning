"""Reviewed teaching pairs for the Fall 2026 beginner snapshots.
Source pages remain intact. Supplemental Chinese translations are explicitly tagged.
"""
import re

def line(en,zh,**kw):return dict(en=en,zh=zh,**kw)
def cn(n):
 d='零一二三四五六七八九'
 if n<10:return d[n]
 if n<100:return (d[n//10] if n//10>1 else '')+'十'+(d[n%10] if n%10 else '')
 return {100:'一百',1000:'一千',10000:'一万'}[n]
NUMBERS='one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()

def content(n):
 pages={}
 def put(page,*pairs):pages[page]=list(pairs)
 if n==1:
  words='Apple Boy Cat Dog Egg Fish Girl Hat Ice Juice Key Lion Moon Nose Orange Pen Queen Rice Sun Tea Umbrella Van Water X-ray Yo-yo Zebra'.split()
  meanings='苹果 男孩 猫 狗 鸡蛋 鱼 女孩 帽子 冰 果汁 钥匙 狮子 月亮 鼻子 橙子 笔 女王 米饭 太阳 茶 雨伞 面包车 水 X光 悠悠球 斑马'.split()
  for i,(word,zh) in enumerate(zip(words,meanings)):
   letter=chr(65+i);put(i+2,line(letter+' '+letter.lower(),'字母 '+letter+'（大写与小写）',kind='letter',readEn=letter,speechKey='letter-name:'+letter.lower(),assessmentSupported=False),line(word,zh))
 if n==3:
  examples=[('There is one apple.','有一个苹果。'),('There are two boys.','有两个男孩。'),('There are three cats.','有三只猫。'),('There are four dogs.','有四只狗。'),('There are five eggs.','有五个鸡蛋。'),('There are six fish.','有六条鱼。'),('There are seven girls.','有七个女孩。'),('There are eight hats.','有八顶帽子。'),('There are nine ice cubes.','有九块冰块。'),('There are ten glasses of juice.','有十杯果汁。'),('There are eleven keys.','有十一把钥匙。'),('This zoo has twelve lions.','这个动物园有十二头狮子。'),('There are thirteen vans in the parking lot.','停车场里有十三辆面包车。'),('This zoo had fourteen zebras.','这个动物园曾有十四匹斑马。'),('There are fifteen oranges.','有十五个橙子。'),('I have 16 pens. pencils','原页同时出现 pens（笔）和 pencils（铅笔），待核对。'),('she became the queen when she was seventeen.','她十七岁时成为了女王。'),('There are eighteen glasses of water.','有十八杯水。'),('He has 19 umbrellas.','他有十九把雨伞。'),('Here are 20 cups of tea.','这里有二十杯茶。')]
  for i,(en,zh) in enumerate(examples,1):
   sentence=line(en,zh,kind='example',translationNote='网页补充译文')
   if i==16:sentence.update(readEn='',practice=False,note='待核对：原页同时出现 pens 与 pencils；保留原文，不作为跟读示范。')
   put(i+1,line(NUMBERS[i-1].capitalize(),cn(i)),sentence)
  for value,en in [(30,'thirty'),(40,'forty'),(50,'fifty'),(60,'sixty'),(70,'seventy'),(80,'eighty'),(90,'ninety'),(100,'one hundred')]:pages[21].append(line(en,cn(value),translationNote='网页补充译文'))
  reading=[('I have eight hats','我有八顶帽子。'),('I drank nineteen cups of tea','我喝了十九杯茶。'),('The zoo has sixteen lions','动物园有十六头狮子。'),('I have fifteen oranges','我有十五个橙子。'),('I drank four glasses of juice','我喝了四杯果汁。'),('I caught three fish','我捉了三条鱼。'),('I boiled seven eggs','我煮了七个鸡蛋。'),('I have twenty one pens','我有二十一支笔。'),('I have eight ice cubes','我有八块冰块。'),('I ate fourteen apples','我吃了十四个苹果。'),('I have five cats','我有五只猫。'),('I have sixteen dogs','我有十六只狗。')]
  put(22,*[line(a,b,kind='example',translationNote='网页补充译文') for a,b in reading])
 if n==4:
  tens=['twenty','thirty','forty','fifty','sixty','seventy','eighty','ninety']
  examples=[('I have twenty pencils.','我有二十支铅笔。'),('I have read over thirty books.','我已经读过三十多本书。'),('This bag costs forty yuan.','这个包四十元。'),('The bathroom is fifty meters away.','洗手间在五十米外。'),('He bought more than sixty bottles of drinks.','他买了六十多瓶饮料。'),('He is seventy years old/ but he still plays basketball /every day.','他七十岁了，但仍然每天打篮球。'),('This box weighs about eighty kilograms.','这个箱子重约八十千克。'),('This team has about ninety people.','这个团队大约有九十人。')]
  for i,tensword in enumerate(tens):
   start=20+i*10;rows=[]
   for j in range(10):
    word=tensword+('-'+NUMBERS[j-1] if j else '')
    rows.append(line(word,cn(start+j),displayEn=str(start+j)+': '+word,translationNote='网页补充译文' if j else ''))
   a,b=examples[i];rows.append(line(a,b,kind='example',readEn=re.sub(r'\s*/\s*',' ',a),translationNote='网页补充译文'))
   put(i+3,*rows)
  put(11,line('one-hundred','一百',readEn='one hundred'),line('one-thousand','一千',readEn='one thousand'),line('ten-thousand','一万',readEn='ten thousand'),line('He got a hundred on his English exam','他的英语考试得了一百分。',kind='example',translationNote='网页补充译文'),line('I employed ten-thousand people.','我雇用了一万人。',kind='example',readEn='I employed ten thousand people.',translationNote='网页补充译文'),line('We bought a thousand cars.','我们买了一千辆汽车。',kind='example',translationNote='网页补充译文'))
  pages[11]=[pages[11][i] for i in [0,3,1,5,2,4]]
 if n==5:
  words=[('Red','红色','This apple is red','这个苹果是红色的。'),('Orange','橘色','This orange is orange.','这个橘子是橘色的。'),('Yellow','黄色','This banana is yellow.','这个香蕉是黄色的。'),('Green','绿色','This tree is green.','这棵树是绿色的。'),('Blue','蓝色','The sky is blue.','天是蓝色的。'),('purple','紫色','The shirt is purple.','这件衣服是紫色的。'),('Pink','粉色','The flowers are pink.','这些花是粉色的。'),('Black','黑色','The smoke is black.','烟是黑色的。'),('Grey','灰色','The cat is grey.','这只猫是灰色的。'),('Gold','金色','My favorite bracelet is gold.','我最喜欢的手链是金色的。'),('Silver','银色','The moon is silver.','月亮是银色的。'),('Bright','亮','This color is very bright.','这个颜色很亮。'),('Dull','暗','The silver is dull.','银色是暗的。')]
  for page,(a,b,c,d) in enumerate(words,3):put(page,line(a,b),line(c,d,kind='example'))
  put(16,line('Everyone answer this question!','大家回答。',kind='instruction',practice=False),line('My favorite color is …','我最喜欢的颜色是……',kind='example'))
  put(17,line('Light VS. Dark','浅色与深色',kind='instruction',practice=False),line('Light','浅色'),line('Your clothes are a light color.','你的衣服是浅色的。',kind='example'),line('Dark','深色'),line('Your clothes are a dark color.','你的衣服颜色很深。',kind='example'))
  put(18,line('It is pretty','很漂亮。',kind='example'),line('It brings fortune','它能带来好运。',kind='example'),line('It reminds me of…','让我想起来……',kind='example'),line('It looks good on me','我穿上很漂亮。',kind='example'),line('Why is that your favorite color?','为什么这是你最喜欢的颜色？',kind='example'))
  pages[18]=[pages[18][i] for i in [4,0,1,2,3]]
 if n==6:
  records=[(3,'Bed','床','The bed is grey.','床是灰色的。'),(4,'Lamp','台灯','The lamp is black.','台灯是黑色的。'),(5,'Bookshelf','书架','This is a white bookshelf.','这是一个白色的书架。'),(6,'Table','桌子','The table is brown.','这个桌子是棕色的。'),(6,'Chair','椅子','The chairs are brown.','这些椅子是棕色的。'),(7,'Curtains','窗帘','This curtain is pink.','这个窗帘是粉色的。'),(8,'Sofa','沙发','This sofa is blue','这个沙发是蓝色的。'),(9,'Door','门','This door is green.','这个门是绿色的。'),(10,'Window','窗户','This window is black.','这个窗户是黑色的。'),(11,'Fridge','冰箱','The fridge is silver.','冰箱是银色的。'),(12,'TV','电视','There is a TV.','这里有一个电视。')]
  for page,a,b,c,d in records:pages.setdefault(page,[]).extend([line(a,b),line(c,d,kind='example')])
  pages[12].insert(1,line('Television','电视'))
 if n==7:
  records={3:[('Sunny','阳光明媚的'),('Sunny day','晴天'),('It is sunny outside.','外面阳光明媚。'),('Today is a sunny day','今天是晴天。')],4:[('Cloudy','阴云密布的'),('Cloudy day','阴天'),('It’s cloudy outside','外面阴云密布。'),('It will be a cloudy day tomorrow','明天会是阴天。')],5:[('Snow','雪'),('Snowy','下雪的'),('Snowing','正在下雪'),('It’s snowing outside','外面在下雪。'),('There is snow on the ground','地面上有积雪。')],6:[('Windy','刮风的'),('It is super windy.','现在风刮得很大。')],7:[('Foggy','有雾的'),('It’s usually foggy in the morning.','早上通常有雾。')],8:[('Rain','雨'),('Rainy','下雨的'),('Raining','正在下雨'),('It is often rainy in London','伦敦经常下雨。')],9:[('Drizzle','毛毛细雨'),("It's only a drizzle",'只不过是毛毛细雨。')],10:[('Shower','阵雨'),('It showered outside just then.','刚刚下了一阵雨。')],11:[('Downpour','倾盆大雨'),('There will be a downpour today.','今天要下一场倾盆大雨。')],12:[('Thunderstorm','雷阵雨'),('My pets are afraid of thunderstorms','我的宠物怕雷阵雨。')],13:[('Thunder','雷声'),('Lightning','闪电'),('There is lightning and thunder during a thunderstorm.','雷阵雨期间会有闪电和雷声。')],14:[('Rainbow','彩虹'),('There will always be a rainbow after rain','雨过后总会有彩虹。')],15:[('Hot','热'),('It’s really hot in the summer.','暑期时格外热。')],16:[('Cold','冷'),('I like winter because it’s cold.','我喜欢冬天，因为天气很冷。')],17:[('Mild','温和的'),('The weather is always mild in fall.','秋天的天气很温和。')]}
  for page,pairs in records.items():put(page,*[line(a,b,kind='example' if len(a.split())>2 else 'vocabulary') for a,b in pairs])
 if n==8:
  records=[('Hand','手','I have two hands.','我有两只手。'),('Foot','脚','I have two feet.','我有两只脚。'),('Nose','鼻子','I have one nose.','我有一个鼻子。'),('Eyes','眼睛','I have two eyes.','我有两只眼睛。'),('Ears','耳朵','I have two ears.','我有两只耳朵。'),('Finger','手指','I have ten fingers.','我有十根手指。'),('Hair','头发','My hair is black.','我的头发是黑色的。'),('Mouth','嘴','I have one mouth.','我有一张嘴。'),('Ankle','脚腕','I have two ankles.','我有两个脚腕。'),('Face','脸','This is my face.','这是我的脸。'),('Stomach','胃','This is my stomach.','这是我的胃。'),('Teeth','牙齿','My teeth are white.','我的牙齿是白色的。'),('Leg','腿','A rabbit has four legs.','兔子有四条腿。'),('Back','背','This is my back.','这是我的背。'),('Wrist','手腕','I have two wrists.','我有两个手腕。')]
  for i,(a,b,c,d) in enumerate(records,3):put(i,line(a,b),line(c,d,kind='example'))
  utterances=[('I have two hands.','我有两只手。'),('I have ten fingers.','我有十根手指。'),('I have two eyes.','我有两只眼睛。'),('I have two ears.','我有两只耳朵。'),('A rabbit has four legs.','兔子有四条腿。'),('It has two ears.','它有两只耳朵。'),('My hair is black.','我的头发是黑色的。'),('My teeth are white.','我的牙齿是白色的。')]
  for i,(a,b) in enumerate(utterances):pages.setdefault(26+i//2,[]).append(line('Person '+str(i%2+1)+': '+a,b,readEn=a,kind='dialogue'))
 if n==9:
  records=[('Wake up','起床','I wake up at 7 o’clock every morning.','我每天早上七点醒来。'),('Shower','洗澡','I shower six times a week.','我每个星期洗六次澡。'),('Wash my face','洗脸','You must remember to wash your face in the morning.','早上的时候你一定要记得洗脸。'),('Breakfast','早饭','Are we having cereal for breakfast again?','我们早上又要吃麦片吗？'),('Brush my teeth','刷牙','My dentist told me to brush my teeth','我的牙医叫我好好刷牙。'),('Brush my hair','梳我的头发','I was brushing my hair this morning.','我今天早上梳了我的头发。'),('Watch the news','看新闻','I was watching the news this morning','我今天早上看了新闻。'),('Vacuum the floor','吸地板','I love to vacuum the floor on Sundays.','我很喜欢星期天的时候吸尘。'),('Washing the dishes','洗碗','I dislike washing the dishes.','我不喜欢洗碗。'),('Cleaning the room','清理房间','The children need to clean their rooms as soon as possible.','这些孩子要尽快清理他们的房间。'),('Make dinner','做晚饭',"She'll be back by the time I make dinner.",'我做晚饭的时候她应该会回来的。'),('Do the laundry','洗衣服','I will do the laundry right away.','我马上洗衣服。'),('Taking out the trash','扔掉垃圾','My mother always makes me take out the trash at night.','我妈妈总是让我晚上把垃圾扔出去。'),('Making my bed','整理我的床','I make my bed every morning.','我每天早上都会整理我的床。')]
  for i,(a,b,c,d) in enumerate(records,3):put(i,line(a,b),line(c,d,kind='example'))
  dialogue={35:[(1,'Hello, how are you?','嗨，你怎么样？'),(2,'I am doing fine. I have a lot of errands though.','还行，不过我有很多杂事要办。'),(1,'Really? All I need to do is wash the dishes.','真的吗？我只需要洗碗。')],36:[(2,'Well I have to take out the garbage, make dinner, and vacuum the floor.','我还要扔垃圾、做晚饭和吸尘。'),(1,'Oh that is a lot. At least you have time to do them in the morning.','那确实挺多事的，不过好在你早上有时间。'),(2,'I wish, I wake up at 8 a.m. and I have to get to school by 8:30.','但愿吧，我八点钟要起床，八点半要到学校。')],37:[(1,'That is very early. I usually take a shower at 9.','那很早哎，我一般九点的时候洗澡。'),(2,'You are very lucky.','那你好幸运。'),(1,'Do you go to school by bus?','你是坐公交车去学校吗？'),(2,'No I walk.','不，我走路。'),(1,'Oh, my dad drives me to school.','哦，我爸爸开车送我去学校。')]}
  for page,rows in dialogue.items():put(page,*[line('Person '+str(who)+': '+a,b,readEn=a,kind='dialogue') for who,a,b in rows])
 return pages

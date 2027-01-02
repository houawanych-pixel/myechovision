// King James verses he may quote, word for word. Anything he quotes or cites that is not here is caught by check().
export const VERSES=`Psalm 23:1|The LORD is my shepherd; I shall not want.
Psalm 23:4|Yea, though I walk through the valley of the shadow of death, I will fear no evil: for thou art with me; thy rod and thy staff they comfort me.
Psalm 30:5|weeping may endure for a night, but joy cometh in the morning.
Psalm 34:18|The LORD is nigh unto them that are of a broken heart; and saveth such as be of a contrite spirit.
Psalm 46:1|God is our refuge and strength, a very present help in trouble.
Psalm 46:10|Be still, and know that I am God.
Psalm 56:3|What time I am afraid, I will trust in thee.
Psalm 121:1|I will lift up mine eyes unto the hills, from whence cometh my help.
Psalm 121:2|My help cometh from the LORD, which made heaven and earth.
Psalm 139:14|I will praise thee; for I am fearfully and wonderfully made.
Psalm 147:3|He healeth the broken in heart, and bindeth up their wounds.
Proverbs 3:5|Trust in the LORD with all thine heart; and lean not unto thine own understanding.
Ecclesiastes 3:1|To every thing there is a season, and a time to every purpose under the heaven.
Isaiah 40:31|But they that wait upon the LORD shall renew their strength; they shall mount up with wings as eagles; they shall run, and not be weary; and they shall walk, and not faint.
Isaiah 41:10|Fear thou not; for I am with thee: be not dismayed; for I am thy God: I will strengthen thee; yea, I will help thee; yea, I will uphold thee with the right hand of my righteousness.
Isaiah 43:1|Fear not: for I have redeemed thee, I have called thee by thy name; thou art mine.
Isaiah 43:2|When thou passest through the waters, I will be with thee.
Lamentations 3:23|They are new every morning: great is thy faithfulness.
Joshua 1:9|Be strong and of a good courage; be not afraid, neither be thou dismayed: for the LORD thy God is with thee whithersoever thou goest.
Micah 6:8|what doth the LORD require of thee, but to do justly, and to love mercy, and to walk humbly with thy God?
Matthew 5:4|Blessed are they that mourn: for they shall be comforted.
Matthew 5:9|Blessed are the peacemakers: for they shall be called the children of God.
Matthew 6:34|Take therefore no thought for the morrow: for the morrow shall take thought for the things of itself. Sufficient unto the day is the evil thereof.
Matthew 7:7|Ask, and it shall be given you; seek, and ye shall find; knock, and it shall be opened unto you.
Matthew 9:12|They that be whole need not a physician, but they that are sick.
Matthew 11:28|Come unto me, all ye that labour and are heavy laden, and I will give you rest.
Matthew 22:39|Thou shalt love thy neighbour as thyself.
Matthew 28:20|lo, I am with you alway, even unto the end of the world.
Mark 4:39|Peace, be still.
Luke 6:31|And as ye would that men should do to you, do ye also to them likewise.
Luke 12:7|But even the very hairs of your head are all numbered. Fear not therefore: ye are of more value than many sparrows.
John 8:12|I am the light of the world: he that followeth me shall not walk in darkness, but shall have the light of life.
John 11:35|Jesus wept.
John 13:34|A new commandment I give unto you, That ye love one another.
John 14:1|Let not your heart be troubled: ye believe in God, believe also in me.
John 14:27|Peace I leave with you, my peace I give unto you: not as the world giveth, give I unto you. Let not your heart be troubled, neither let it be afraid.
John 16:33|In the world ye shall have tribulation: but be of good cheer; I have overcome the world.
1 Corinthians 13:13|And now abideth faith, hope, charity, these three; but the greatest of these is charity.
Galatians 6:2|Bear ye one another's burdens, and so fulfil the law of Christ.
Philippians 4:13|I can do all things through Christ which strengtheneth me.
1 Peter 5:7|Casting all your care upon him; for he careth for you.
1 John 4:18|There is no fear in love; but perfect love casteth out fear.`.split('\n').map(l=>l.split('|'));
const norm=s=>s.toLowerCase().replace(/[’‘]/g,"'").replace(/[^a-z0-9']+/g,' ').trim(),TEXT=VERSES.map(v=>norm(v[1])),REFS=new Set(VERSES.map(v=>v[0].toLowerCase()));
const BOOK='(?:genesis|exodus|leviticus|numbers|deuteronomy|joshua|judges|ruth|(?:1|2|first|second) (?:samuel|kings|chronicles|corinthians|thessalonians|timothy|peter)|ezra|nehemiah|esther|job|psalms?|proverbs|ecclesiastes|song of (?:solomon|songs)|isaiah|jeremiah|lamentations|ezekiel|daniel|hosea|joel|amos|obadiah|jonah|micah|nahum|habakkuk|zephaniah|haggai|zechariah|malachi|matthew|mark|luke|(?:(?:1|2|3|first|second|third) )?john|acts|romans|galatians|ephesians|philippians|colossians|titus|philemon|hebrews|james|jude|revelation)';
const NUM='(?:\\d+|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)(?:[- ](?:and[- ])?(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred))*)';
const CITE=new RegExp(`\\b(${BOOK}),? (?:chapter )?(${NUM})(?:(?::|,? verses? |, )(${NUM}))?`,'gi');
const W={one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,twelve:12,thirteen:13,fourteen:14,fifteen:15,sixteen:16,seventeen:17,eighteen:18,nineteen:19,twenty:20,thirty:30,forty:40,fifty:50,sixty:60,seventy:70,eighty:80,ninety:90};
const n=s=>/^\d+$/.test(s)?+s:s.toLowerCase().split(/[- ]/).reduce((a,w)=>w==='hundred'?(a||1)*100:a+(W[w]||0),0);
const book=b=>b.toLowerCase().replace(/^psalms$/,'psalm').replace(/^first /,'1 ').replace(/^second /,'2 ').replace(/^third /,'3 ');
// True when every citation is on the list and every quotation of five words or more really is scripture from it.
export function check(t){for(const m of t.matchAll(CITE)){if(!m[3]||!REFS.has(`${book(m[1])} ${n(m[2])}:${n(m[3])}`))return false}for(const m of t.matchAll(/["“]([^"”]{12,})["”]/g)){const q=norm(m[1]);if(q.split(' ').length>=5&&!TEXT.some(v=>v.includes(q)||q.includes(v)))return false}return true}
// Last resort: drop the sentences that carry an unchecked verse and keep the rest.
export function strip(t){return (t.match(/[^.!?]+[.!?]+["”’]*|[^.!?]+$/g)||[]).filter(s=>{CITE.lastIndex=0;return !CITE.test(s)&&!/["“”]/.test(s)}).join(' ').replace(/\s+/g,' ').trim()}

// A few verses that fit what was just said, so each message stays small. The check above still knows the whole list.
const FIT=[[/afraid|fear|scare|anxi|worr|nervous|panic/i,['Isaiah 41:10','Psalm 56:3','John 14:27','Psalm 23:4']],[/grief|griev|died|death|loss|lost|mourn|funeral|miss (him|her|them)/i,['Psalm 34:18','Matthew 5:4','John 11:35','Psalm 30:5']],[/sick|ill|doctor|hospital|wound|pain|hurt|heal|surgery/i,['Matthew 9:12','Psalm 46:1','Psalm 147:3','Psalm 23:4']],[/tired|exhaust|heavy|burden|weary|stress|too much/i,['Matthew 11:28','Isaiah 40:31','1 Peter 5:7']],[/alone|lonely|nobody|abandon/i,['Isaiah 43:2','Joshua 1:9','Isaiah 43:1']],[/worth|failure|failed|useless|ugly|small|not enough|ashamed|shame/i,['Psalm 139:14','Luke 12:7','Isaiah 43:1','Lamentations 3:23']],[/tomorrow|future|money|bills|job|work/i,['Matthew 6:34','Proverbs 3:5','Philippians 4:13']],[/brother|sister|friend|family|wife|husband|son|daughter|kids|neighbou?r|love/i,['Galatians 6:2','1 Corinthians 13:13','John 13:34']],[/angry|anger|enemy|revenge|forgiv|fight|unfair|injust/i,['Matthew 5:9','Luke 6:31','Micah 6:8']],[/quiet|peace|rest|sleep|calm/i,['Psalm 46:10','John 14:27','Mark 4:39']],[/seek|search|lost|guid|direction|decide|pray/i,['Matthew 7:7','Proverbs 3:5','John 8:12']]];
export function fitting(text){const s=new Set(['Matthew 28:20']);for(const [re,refs] of FIT)if(re.test(text))for(const r of refs)if(s.size<9)s.add(r);for(const r of ['Psalm 23:1','Psalm 46:10','John 14:27','Matthew 11:28'])if(s.size<6)s.add(r);return VERSES.filter(v=>s.has(v[0]))}

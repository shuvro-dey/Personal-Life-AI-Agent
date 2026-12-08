"""Registration identity validation (REV8): real-email + real-name checks.

Stdlib only, zero cost, no third-party API.

Email policy (deliberately conservative -- the verification code is the
ownership proof):
  * reject known disposable / temporary-mail domains (bundled blocklist)
    and domains whose name itself advertises throwaway mail;
  * reject reserved/example domains that can never receive mail;
  * reject domains that definitively do not exist / cannot receive mail,
    proven by a DNS MX lookup over UDP (stdlib socket, no library);
  * FAIL OPEN when DNS is unreachable or times out (offline laptop demo):
    an unproven domain is accepted and the verification code decides;
  * education domains (.edu, .edu.<cc>, .ac.<cc>, diu.edu.bd,
    daffodilvarsity.edu.bd) bypass the keyword heuristics, and ID-style
    local parts (221-15-1234@diu.edu.bd) are accepted;
  * odd-but-real addresses are accepted: numeric local parts, company
    domains, unfamiliar providers.
Gmail/googlemail aliases (dots and +suffix) normalise to one mailbox for
uniqueness, so one Gmail inbox cannot create many accounts.

Name policy: fake/joke words and phrases (English + Bengali
transliteration), letters only (Latin + Bengali script), each part at
least 2 characters, no repeated-character spam, light gibberish checks
(vowel presence, consonant-cluster limit). A common-names list is only a
positive signal that relaxes the gibberish checks -- never a hard gate,
so an uncommon real name is still accepted. Honest limit: a fake name
that looks exactly like a real name cannot be caught without ID proof.
"""
import re
import socket
import struct
import time

# ---------------------------------------------------------------- email

DISPOSABLE_DOMAINS = frozenset("""
mailinator.com guerrillamail.com guerrillamailblock.com 10minutemail.com
10minutemail.net 10minutemail.org yopmail.com yopmail.fr yopmail.net
temp-mail.org temp-mail.io temp-mail.com temp-mail.net tempmail.com
tempmail.net tempmail.org tempmail.io tempmailo.com throwawaymail.com
sharklasers.com getnada.com mohmal.com dispostable.com maildrop.cc
trashmail.com trashmail.net trashmail.org fakeinbox.com fakemail.net
mailnesia.com mailcatch.com mytemp.email tempinbox.com inboxbear.com
burnermail.io guerrillamail.info guerrillamail.biz guerrillamail.de
grr.la pokemail.net spam4.me binkmail.com bobmail.info chrismail.com
devnullmail.com e4ward.com emailtemporario.com.br fake-mail.com
fakemailgenerator.com disposablemail.com disposable-email.com
emailondeck.com getairmail.com hidemyass.com jetable.org mail-temp.com
mail-temporaire.fr mail4trash.com mailbidon.com mailforspam.com
mailimate.com mailin8r.com mailinator.net mailinator.org mailinator2.com
mailme.lv mailmetrash.com mailsac.com mailtemp.info mailtemporaire.com
mailtemporaire.fr mailtothis.com mailzilla.com mintemail.com mytrashmail.com
nobulk.com nomail.xl.cx nospam.ze.tc nospamfor.us nowmymail.com
objectmail.com obobbo.com oneoffemail.com onewaymail.com opayq.com
otherinbox.com ovpn.to pjjkp.com pookmail.com proxymail.eu prtnx.com
putthisinyourspamdatabase.com quickinbox.com rcpt.at reallymymail.com
regbypass.com safetymail.info schafmail.de sendspamhere.com sharklasers.com
shieldemail.com shiftmail.com shortmail.net sneakemail.com sofort-mail.de
sogetthis.com spamavert.com spambob.com spambob.net spambob.org spambox.us
spamcero.com spamcorptastic.com spamday.com spamex.com spamfree24.com
spamfree24.de spamfree24.eu spamfree24.info spamfree24.net spamfree24.org
spamgoes.in spamgourmet.com spamgourmet.net spamgourmet.org spamhole.com
spamify.com spaminator.de spaml.com spaml.de spammotel.com spamoff.de
spamspot.com spamthisplease.com spamtrail.com speed.1s.fr spikio.com
stinkefinger.net stuffmail.de super-auswahl.de superrito.com suremail.info
talkinator.com tempemail.biz tempemail.com tempemail.net tempinbox.co.uk
tempmail.de tempmail.eu tempmailer.com tempmailer.de temporaryemail.net
temporaryforwarding.com temporaryinbox.com thanksnospam.info thankyou2010.com
thisisnotmyrealemail.com throwawayemailaddresses.com throwawaymail.com
tilien.com tmail.com tmail.ws tmpbox.net tmpeml.com tmpmail.net tmpmail.org
toiea.com toomail.biz topranklist.de tradermail.info trash-amil.com
trash-mail.at trash-mail.com trash-mail.de trash2009.com trashdevil.com
trashemail.de trashmail.at trashmail.com trashmail.de trashmail.me
trashmail.net trashmail.org trashymail.com trashymail.net trbvm.com
trialmail.de trickmail.net trillianpro.com turboinbox.com twinmail.de
tyldd.com uggsrock.com umail.net unmail.com urhen.com uroid.com us.af
venompen.com veryrealemail.com vidchart.com viewcastmedia.com viewcastmedia.net
viewcastmedia.org viralplays.com vmailing.info vmani.com vmsky.com
vrmtr.com vubby.com w3.to watchever.biz webemail.me wegwerf-email.de
wegwerf-email.net wegwerfemail.com wegwerfemail.de wegwerfmail.de
wegwerfmail.info wegwerfmail.net wegwerfmail.org wetrainbayarea.com
wetrainbayarea.org wh4f.org whatiaas.com whatpaas.com whiffles.org
whopy.com whtjddn.33mail.com wickmail.net willhackforfood.biz willselfdestruct.com
winemaven.info wilemail.com wmail.cf woof-woof.com worldspace.link
wosaddict.com wpdfs.com wreckmail.com wronghead.com wuzup.net wuzupmail.net
www.e4ward.com www.mailinator.com wwwnew.eu xagloo.com xails.com xboxmail.com
xcpy.com xemaps.com xents.com xmail.com xoxy.net xrho.com xwaretech.com
xww.ro xyzfree.net yapped.net yep.it ymail.net yogamaven.com yomail.info
yopmail.com yopmail.fr yopmail.net yopmail.org yopmail.pp.ua yopmail.top
yopmail.xyz yourspamgoes.in yrmail.com yuurok.com z1p.biz zahav.net.il
ze.tc zep-hyr.com zhaowei.net ziplip.com zippymail.info zoaxe.com
zoemail.com zoemail.net zoemail.org zomg.info zorpia.com zumpul.com
0-mail.com 0815.ru 0815.ry 0clickemail.com 0hio.net 0sg.net 0wnd.net
0wnd.org 10-mail.com 1000rebates.stream 101mail.com 10mail.org 10mail.xyz
10minutemail.co.uk 10minutemail.com 10minutemail.de 10minutemail.net
10minutemail.nl 10minutemail.org 10minutemail.pl 10minutemail.ro
10minutemail.ru 10minutemail.us 10minutemailbox.com 10minutenmail.de
10minutenmail.info 10minutenmail.net 10minutenmail.org 10minutenmail.xyz
10minutenemail.de 10minutenemail.info 10minutenemail.net 10minutenemail.org
10minutenemail.xyz 10minutesmail.com 10minutesmail.de 10minutesmail.info
10minutesmail.net 10minutesmail.org 10minutesmail.ru 10minutesmail.xyz
10minutmail.com 10minutmail.de 10minutmail.info 10minutmail.net
10minutmail.org 10minutmail.ru 10minutmail.xyz 123-m.com 123mail.cl
123mail.org 1-8.biz 1amresearch.com 1b3c1.com 1blackmoon.com 1box.site
1clck2.com 1mail.ml 1mail.net 1pad.de 1s.fr 1secmail.com 1secmail.net
1secmail.org 1to1mail.org 1usemail.com 20email.eu 20mail.in 20mail.it
20minutemail.com 20minutemail.it 21cn.com 234mail.com 24horas.com
24hourmail.com 24hourmail.net 2918.biz 2bmail.com 2dmail.com 2emailock.com
2mailnext.com 2nd-mail.com 2prong.com 2sea.org 2trom.com 30minutemail.com
30minutemail.net 30minutemail.org 30minutenmail.com 30minutenmail.de
30minutenmail.info 30minutenmail.net 30minutenmail.org 30minutenmail.xyz
33mail.com 3423.org 353mail.com 3d-painting.com 3email.com 3mail.rocks
3trtretgfrfe.tk 4-mail.net 4057.com 444.net 4email.com 4email.net
4mail.cf 4mail.com 4mail.ga 4mail.ml 4mail.tk 4mail.top 4mail.xyz
4warding.com 4warding.net 4warding.org 5-mail.info 5-mail.net 5-mail.org
5box.org 5email.com 5ghgfhfghfgh.tk 5mail.cf 5mail.ga 5mail.ml 5mail.tk
5mail.top 5mail.xyz 5mailbox.com 5minutemail.com 5minutemail.net
5minutemail.org 5minutemail.xyz 5minutenmail.com 5minutenmail.de
5minutenmail.info 5minutenmail.net 5minutenmail.org 5minutenmail.xyz
5minutenemail.com 5minutenemail.de 5minutenemail.info 5minutenemail.net
5minutenemail.org 5minutenemail.xyz 5minutesmail.com 5minutesmail.de
5minutesmail.info 5minutesmail.net 5minutesmail.org 5minutesmail.ru
5minutesmail.xyz 5minutmail.com 5minutmail.de 5minutmail.info
5minutmail.net 5minutmail.org 5minutmail.ru 5minutmail.xyz 60minutemail.com
60minutemail.net 60minutemail.org 60minutemail.xyz 60minutenmail.com
60minutenmail.de 60minutenmail.info 60minutenmail.net 60minutenmail.org
60minutenmail.xyz 60minutenemail.com 60minutenemail.de 60minutenemail.info
60minutenemail.net 60minutenemail.org 60minutenemail.xyz 60minutesmail.com
60minutesmail.de 60minutesmail.info 60minutesmail.net 60minutesmail.org
60minutesmail.ru 60minutesmail.xyz 60minutmail.com 60minutmail.de
60minutmail.info 60minutmail.net 60minutmail.org 60minutmail.ru
60minutmail.xyz 675hosting.com 675hosting.net 675hosting.org
armyspy.com cuvox.de dayrep.com einrot.com fleckens.hu gustr.com
jourrapide.com rhyta.com superrito.com teleworm.us
""".split())

RESERVED_DOMAINS = frozenset("""
example.com example.org example.net example.edu test.com test.org test.net
localhost localhost.com invalid invalid.com local domain.com email.com
yourmail.com yourdomain.com mail.com.abc abc.com xyz.com
""".split())
RESERVED_SUFFIXES = (".example", ".invalid", ".test", ".localhost", ".local")

# Keyword heuristics: only unambiguous throwaway-mail vocabulary.
DISPOSABLE_KEYWORDS = (
    "mailinator", "guerrillamail", "10minutemail", "10minute-mail",
    "tempmail", "temp-mail", "temp_mail", "throwaway", "disposablemail",
    "disposable-mail", "trashmail", "fakeinbox", "fakemail", "fake-mail",
    "burnermail", "sharklasers", "yopmail", "getnada", "mohmal",
    "dispostable", "minute-mail", "minutemail", "temporarymail",
    "temporary-mail", "tempinbox", "maildrop", "spamgourmet",
    "wegwerf", "jetable", "mailnesia", "inboxbear", "spambox",
    "oneoffmail", "throwawaymail",
)

# Well-known real providers: never heuristic-rejected.
KNOWN_PROVIDERS = frozenset("""
gmail.com googlemail.com yahoo.com yahoo.co.uk yahoo.co.in ymail.com
outlook.com hotmail.com live.com msn.com icloud.com me.com mac.com
proton.me protonmail.com pm.me zoho.com zohomail.com aol.com
yandex.com yandex.ru mail.ru gmx.com gmx.net web.de fastmail.com
tutanota.com tuta.io hey.com duck.com qq.com 163.com 126.com sina.com
naver.com daum.net rediffmail.com inbox.com startmail.com mailbox.org
posteo.de runbox.com hushmail.com kolabnow.com disroot.org riseup.net
""".split())

EDU_EXACT = frozenset({"diu.edu.bd", "daffodilvarsity.edu.bd"})


def is_education_domain(domain):
    d = (domain or "").lower().strip(".")
    if d in EDU_EXACT:
        return True
    labels = d.split(".")
    if len(labels) >= 2 and labels[-1] == "edu":
        return True                      # mit.edu
    if len(labels) >= 3 and labels[-2] in ("edu", "ac"):
        return True                      # du.ac.bd, diu.edu.bd, ox.ac.uk
    return False


def normalize_email(email):
    """Canonical mailbox identity for uniqueness. Gmail/googlemail:
    dots removed from local part, +suffix stripped, domain -> gmail.com.
    Other providers: lower-cased address unchanged."""
    e = (email or "").strip().lower()
    if "@" not in e:
        return e
    local, domain = e.rsplit("@", 1)
    if domain in ("gmail.com", "googlemail.com"):
        local = local.split("+", 1)[0].replace(".", "")
        return local + "@gmail.com"
    return e


_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$")


def _dns_query(name, qtype, server, timeout):
    """One DNS question over UDP. Returns (rcode, answer_count) or
    None when unreachable / timed out / malformed (fail-open signal)."""
    tid = int(time.time() * 1000) & 0xFFFF
    flags = 0x0100  # recursion desired
    header = struct.pack(">HHHHHH", tid, flags, 1, 0, 0, 0)
    qname = b"".join(bytes([len(p)]) + p.encode("idna")
                     for p in name.strip(".").split(".")) + b"\x00"
    packet = header + qname + struct.pack(">HH", qtype, 1)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(timeout)
        sock.sendto(packet, (server, 53))
        deadline = time.time() + timeout
        while time.time() < deadline:
            data, _addr = sock.recvfrom(2048)
            if len(data) < 12:
                continue
            rid, rflags, _qd, an, _ns, _ar = struct.unpack(">HHHHHH",
                                                           data[:12])
            if rid != tid:
                continue
            return rflags & 0x000F, an
        return None
    except (OSError, UnicodeError):
        return None
    finally:
        sock.close()


_MX_CACHE = {}


def domain_can_receive_mail(domain, timeout=2.0, dns_query=None):
    """True  -> MX (or A fallback) exists.
    False -> definitive: NXDOMAIN, or no MX and no A record.
    None  -> DNS unreachable/timeout: caller must FAIL OPEN."""
    d = (domain or "").lower().strip(".")
    if d in _MX_CACHE:
        return _MX_CACHE[d]
    query = dns_query or _dns_query
    result = None
    for server in ("8.8.8.8", "1.1.1.1"):
        mx = query(d, 15, server, timeout)          # MX
        if mx is None:
            continue
        rcode, answers = mx
        if rcode == 3:                              # NXDOMAIN
            result = False
            break
        if rcode != 0:
            continue                                # SERVFAIL etc: try next
        if answers > 0:
            result = True
            break
        a = query(d, 1, server, timeout)            # implicit-MX A fallback
        if a is None:
            result = None
            break
        rcode_a, answers_a = a
        if rcode_a == 3:
            result = False
        elif rcode_a == 0:
            result = answers_a > 0
        break
    _MX_CACHE[d] = result
    return result


def validate_registration_email(email, lang="bn", check_mx=True,
                                dns_query=None):
    """Returns (ok, error_message_or_None). Messages are honest and in
    the user's language; both languages are included so the reason is
    never hidden behind a language the reader may not know."""
    e = (email or "").strip().lower()
    bn = lang != "en"
    if not e or len(e) > 254 or not _EMAIL_RE.match(e):
        return False, ("সঠিক ইমেইল ঠিকানা দিন। / Please enter a valid "
                       "email address.")
    local, domain = e.rsplit("@", 1)
    if (local.startswith(".") or local.endswith(".") or ".." in local
            or len(local) > 64):
        return False, ("সঠিক ইমেইল ঠিকানা দিন। / Please enter a valid "
                       "email address.")
    labels = domain.split(".")
    if len(labels[-1]) < 2 or labels[-1].isdigit():
        return False, ("সঠিক ইমেইল ঠিকানা দিন। / Please enter a valid "
                       "email address.")
    if domain in RESERVED_DOMAINS or domain.endswith(RESERVED_SUFFIXES):
        return False, ("এই ইমেইল ডোমেইনটি আসল নয় — নিজের আসল ইমেইল "
                       "দিন। / This email domain is not a real mailbox "
                       "domain — please use your real email.")
    edu = is_education_domain(domain)
    # Disposable: exact domain or any parent domain on the blocklist.
    parts = domain.split(".")
    for i in range(len(parts) - 1):
        if ".".join(parts[i:]) in DISPOSABLE_DOMAINS:
            return False, ("অস্থায়ী (temporary) ইমেইল দিয়ে অ্যাকাউন্ট "
                           "খোলা যাবে না — নিজের আসল ইমেইল দিন। / "
                           "Temporary/disposable email addresses cannot "
                           "be used — please register with your real "
                           "email.")
    if not edu and domain not in KNOWN_PROVIDERS:
        squashed = domain.replace(".", "-")
        if any(k in squashed for k in DISPOSABLE_KEYWORDS):
            return False, ("অস্থায়ী (temporary) ইমেইল দিয়ে অ্যাকাউন্ট "
                           "খোলা যাবে না — নিজের আসল ইমেইল দিন। / "
                           "Temporary/disposable email addresses cannot "
                           "be used — please register with your real "
                           "email.")
    if check_mx and domain not in KNOWN_PROVIDERS:
        can = domain_can_receive_mail(domain, dns_query=dns_query)
        if can is False:
            return False, ("এই ইমেইল ডোমেইনটির অস্তিত্ব পাওয়া যায়নি "
                           "বা এতে মেইল পৌঁছায় না — ঠিকানা যাচাই করে "
                           "নিজের আসল ইমেইল দিন। / This email domain "
                           "does not exist or cannot receive mail — "
                           "please check the address and use your real "
                           "email.")
        # can is None -> DNS unreachable: fail open, verification code
        # is the ownership proof.
    return True, None


# ----------------------------------------------------------------- names

FAKE_NAME_WORDS = frozenset("""
boyfriend girlfriend lover love king queen boss hacker anonymous anon
test tester testing admin administrator user username guest demo sample
example unknown nobody someone anyone everyone prince princess villain gangster mafia don
prophet cute sweet baby babu sona pakhi pagol pagli dusto
bhalobasha valobasha prem premik premika raja rani badshah nawab
sultan emperor superstar celebrity famous viral tiktok facebook
youtube instagram robot ai bot system root superuser owner founder
ceo manager sir madam mister miss mrs mr dr doctor professor teacher
student player gamer killer hunter sniper legend champion winner
loser fool idiot stupid crazy mad psycho ghost demon vampire zombie
monster dragon phoenix unicorn ninja samurai warrior fighter boxer
cricketer footballer singer dancer actor actress model
""".split())

FAKE_NAME_PHRASES = (
    "i love", "love you", "love u", "my love", "your love", "king boss",
    "boss king", "mr king", "miss queen", "the king", "the queen",
    "the boss", "no name", "noname", "your name", "my name", "first name",
    "last name", "full name", "real name", "fake name", "ami tomake",
    "tumi amar", "amar jan", "amar sona", "amar babu", "tomar jan",
    "bhalobasi", "valobasi", "pagol chele", "pagli meye", "dusto chele",
    "cute boy", "cute girl", "sweet boy", "sweet girl", "bad boy",
    "bad girl", "good boy", "good girl", "lonely boy", "lonely girl",
    "broken heart", "sad boy", "sad girl", "attitude boy", "attitude girl",
)

# Positive signal only: relaxes gibberish checks, never required.
COMMON_NAMES = frozenset("""
shuvro dey sumaiya rahman ashraf john kelvin md mohammad muhammad
mohammed ahmed ali hasan hassan hossain husain islam khan chowdhury
sarker sarkar das roy sen paul nath barua chakma marma tripura
arif nusrat fatema fatima ayesha aisha maryam mariam khadija khatun
begum akter akhtar sultana parvin parveen nahar jahan ara yasmin
shamim shahid shahriar shakhawat shakil shanto shanta shirin shirley
tanvir tanveer tanzim tasnim tasnia tania rania rony roni ronnie
rakib rakibul rafi rafiq rahim karim karimullah jalal jalaluddin
kamal kamrul kamruzzaman jamal jamaluddin nizam nizamuddin siraj
sirajul anwar anis anisur anisul aziz azizul azizur habib habibur
habibullah harun harunur rashid rashida rashed rasheda morshed
morsheda khorshed khorsheda monir monira monirul moniruzzaman
nazrul nazrulul nazmul nazmulul nazma nazmin naznin najnin najma
faruk farukhi faruque faruq farhana farhan farhad farida farid
ferdous ferdousi ferdousa ferdousul ferdousur ferdousi ferdousa
imran imrul imranul imranur imranhossain imranhasan imranahmed
sakib sakibul sakibur sakibhasan sakibahmed sakibhossain sakibuddin
tamim tamimul tamimur tamimhasan tamimahmed tamimhossain tamimuddin
mashrafi mashrafe mashrafee mashrafiuddin mashrafihasan mashrafiahmed
mushfiq mushfiqur mushfiqul mushfiqurrahman mushfiqurrahim mushfiqurkarim
mahmudullah mahmud mahmuda mahmudul mahmudur mahmudhasan mahmudahmed
liton litonul litonur litonhasan litonahmed litonhossain litonuddin
soumya soumyo soumyajit soumyadeep soumyaranjan soumyakanti soumyabrata
sourav sourabh souravul souravur souravhasan souravahmed souravhossain
anup anupam anupama anupamol anupamur anupamhasan anupamahmed
pranab pranabol pranabur pranabhasan pranabahmed pranabhossain
dipankar dipankarul dipankarur dipankarhasan dipankarahmed
subrata subratul subratur subratahasan subrataahmed subratahossain
debashish debashishul debashishur debashishhasan debashishahmed
utpal utpalul utpalur utpalhasan utpalahmed utpalhossain utpaluddin
bipul bipulul bipulur bipulhasan bipulahmed bipulhossain bipuluddin
kajol kajolul kajolur kajolhasan kajolahmed kajolhossain kajoluddin
milon milonul milonur milonhasan milonahmed milonhossain milonuddin
sumon sumonul sumonur sumonhasan sumonahmed sumonhossain sumonuddin
ripon riponul riponur riponhasan riponahmed riponhossain riponuddin
liton litonul litonur litonhasan litonahmed litonhossain litonuddin
james mary robert patricia michael jennifer william linda david
elizabeth richard barbara joseph susan thomas jessica charles sarah
daniel karen matthew nancy donald lisa mark betty paul margaret
andrew sandra joshua ashley kenneth kimberly kevin emily brian
michelle george dorothy timothy amanda ronald melissa anthony deborah
jason stephanie jeffrey rebecca ryan laura jacob sharon gary cynthia
nicholas kathleen eric amy jonathan angela stephen shirley larry anna
justin brenda scott pamela brandon emma benjamin nicole samuel helen
gregory samantha alexander katherine patrick christine frank debra
raymond rachel jack carolyn dennis christine jerry marie tyler diana
aaron julie jose joyce adam virginia nathan victoria zachary kelly
kyle lauren noah christina ethan ruth juan joan albert evelyn willie
judith philip andrea arthur hannah lawrence megan jordan cheryl bryan
jacqueline billy martha bruce madison gabriel teresa logan janice alan
kathryn juanita albert ann willie kathleen philip joyce wayne marie
ralph diana eugene julie russell heather bobby teresa victor doris
martin gloria ernest evelyn phillip jean todd cheryl jesse katherine
craig joan alan ashley shawn judy clarence rose sean janice philip
kathy chris christina johnny lauren earl joan jimmy evelyn danny
judith bryan andrea ralph hannah roy megan eugene cheryl randy
katherine vincent janice russell rose elijah janice louis kathleen
philip joyce johnny marie bradley diana
""".split())

_VOWELS = set("aeiouy")
# Bengali vowels / vowel signs (matra) -- presence counts as a vowel.
_BN_VOWELS = set("অআইঈউঊঋএঐওঔািীুূৃেৈোৌ")


def _name_part_ok(part, full_lower):
    p = part.strip()
    if len(p) < 2:
        return False
    if not re.fullmatch(r"[A-Za-z\u0980-\u09FF'’\- ]+", p):
        return False
    letters = [c for c in p if c.isalpha()]
    if len(letters) < 1:
        return False
    low = p.lower()
    # repeated-character spam: aaaa, bbbbb, or one char dominating
    if re.search(r"(.)\1\1", low):
        return False
    if len(set(low.replace(" ", ""))) == 1:
        return False
    words = [w for w in re.split(r"[\s\-']+", low) if w]
    for w in words:
        if w in FAKE_NAME_WORDS:
            return False
        if w in COMMON_NAMES:
            continue
        if re.search(r"(.)\1\1", w):
            return False
        latin = [c for c in w if "a" <= c <= "z"]
        bn = [c for c in w if "\u0980" <= c <= "\u09FF"]
        if latin and not bn:
            if len(w) >= 3 and not any(c in _VOWELS for c in w):
                return False            # asdfgh-style / no vowel
            # consonant cluster of 5+ in a row = keyboard mash
            if re.search(r"[^aeiouy]{5,}", w):
                return False
            # keyboard-row mash
            if w in ("asdf", "asdfg", "asdfgh", "qwerty", "qwert",
                     "zxcvb", "zxcvbn", "hjkl", "poiuy", "lkjhg",
                     "mnbvc", "abcd", "abcde", "abcdef"):
                return False
        if bn and not latin:
            if len(w) >= 3 and not any(c in _BN_VOWELS for c in w):
                return False
    return True


def validate_real_name(first, middle, last, lang="bn"):
    """Returns (ok, error_or_None). Middle may be empty."""
    parts = [first or "", middle or "", last or ""]
    full = " ".join(p.strip() for p in parts if p and p.strip())
    low = " " + re.sub(r"\s+", " ", full.lower()) + " "
    msg = ("নিজের আসল নাম দিন — ভুয়া বা মজার নাম দিয়ে অ্যাকাউন্ট খোলা "
           "যাবে না। / Please enter your real name — fake or joke "
           "names cannot be used to open an account.")
    for phrase in FAKE_NAME_PHRASES:
        if " " + phrase + " " in low:
            return False, msg
    # first + last required parts; middle optional but validated if given
    if not _name_part_ok(parts[0], low):
        return False, msg
    if parts[1].strip() and not _name_part_ok(parts[1], low):
        return False, msg
    if not _name_part_ok(parts[2], low):
        return False, msg
    return True, None

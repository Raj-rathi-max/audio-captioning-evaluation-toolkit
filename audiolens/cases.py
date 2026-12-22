"""Authored synthetic reference and deliberately varied candidate fixtures."""
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Case:
    id: str
    title: str
    task: str
    language: str
    source: str
    reference: str
    candidate: str
    required: tuple[str, ...]
    forbidden: tuple[str, ...] = ()
    condition: str = "clean"
    note: str = ""
    expected: str = "PASS"

    def data(self):
        return asdict(self)


def c(n, title, task, lang, source, reference, candidate, required, forbidden=(), condition="clean", note="", expected="PASS"):
    return Case(f"AL-{n:02}", title, task, lang, source, reference, candidate, tuple(required), tuple(forbidden), condition, note, expected)

# Source speech is synthetic English. Translation references are authored target-language text;
# these fixtures represent candidate outputs rather than claims about a real ASR model.
CASES = [
 c(1,"Appointment time","Transcription","English","Your appointment is at nine thirty on Monday.","Your appointment is at nine thirty on Monday.","Your appointment is at nine thirty on Monday.",["nine thirty","Monday"],note="Exact word match, punctuation ignored."),
 c(2,"Shipping address change","Transcription","English","Please send the package to the new office.","Please send the package to the new office.","Please send the packet to the new office.",["new office"],condition="quiet",note="One substitution.",expected="REVIEW"),
 c(3,"Inventory count","Transcription","English","There are twelve boxes and five spare labels.","There are twelve boxes and five spare labels.","There are boxes and spare labels.",["twelve","five"],note="Missing quantities are important.",expected="FAIL"),
 c(4,"Meeting reminder","Transcription","English","The meeting begins at two in the afternoon.","The meeting begins at two in the afternoon.","The meeting begins at two in the afternoon.",["two","afternoon"],condition="noise",note="Low-level synthetic background noise."),
 c(5,"Spelling correction","Transcription","English","The report includes a preliminary analysis.","The report includes a preliminary analysis.","The report includes a preliminry analysis.",["analysis"],note="Character-level spelling error.",expected="REVIEW"),
 c(6,"Customer refund","Transcription","English","The refund will arrive within five business days.","The refund will arrive within five business days.","The refund will arrive immediately.",["five business days"],condition="quiet",note="Changed timeframe.",expected="FAIL"),
 c(7,"Repeated words","Transcription","English","Please check the final totals before submitting.","Please check the final totals before submitting.","Please please check the final totals before submitting.",["final totals"],note="One insertion.",expected="REVIEW"),
 c(8,"Library return","Transcription","English","Return the library book by Friday evening.","Return the library book by Friday evening.","return the library book by friday evening",["Friday evening"],condition="noise",note="Case and punctuation normalization."),
 c(9,"Bus route","Transcription","English","Take the second bus to the central station.","Take the second bus to the central station.","Take the first train to the central station.",["second bus","central station"],note="Wrong mode of transport.",expected="FAIL"),
 c(10,"Order confirmation","Transcription","English","Your order has been confirmed and packed.","Your order has been confirmed and packed.","Your order has been confirmed and packed.",["confirmed","packed"],condition="clip",note="Synthetic clipping; text can still be right."),
 c(11,"Door chime","Captioning","English","Please wait outside the office.","[Chime] Please wait outside the office.","[Chime] Please wait outside the office.",["chime","wait outside"],condition="chime",note="Audible chime followed by spoken line."),
 c(12,"Background buzz","Captioning","English","The machine is ready to start.","[Buzzing] The machine is ready to start.","The machine is ready to start.",["buzzing","machine is ready"],condition="buzz",note="Missing non-speech sound cue.",expected="FAIL"),
 c(13,"Two short tones","Captioning","English","The timer has finished.","[Two beeps] The timer has finished.","[Two beeps] The timer has finished.",["two beeps","timer has finished"],condition="beeps"),
 c(14,"Quiet announcement","Captioning","English","The doors are now open.","The doors are now open.","[Applause] The doors are now open.",["doors are now open"],["applause"],condition="quiet",note="Unsupported sound tag.",expected="FAIL"),
 c(15,"Interruption cue","Captioning","English","Please review the document today.","[Beep] Please review the document today.","[Beep] Please review the document today.",["beep","document today"],condition="chime"),
 c(16,"Noise cue","Captioning","English","Your seat is near the window.","[Background noise] Your seat is near the window.","[Background noise] Your seat is near the window.",["background noise","window"],condition="noise"),
 c(17,"Speaker message","Captioning","English","The workshop starts at ten.","[Speaker] The workshop starts at ten.","[Speaker] The workshop starts at eleven.",["speaker","at ten"],note="Inaccurate spoken content.",expected="FAIL"),
 c(18,"Soft announcement","Captioning","English","The lights will turn off soon.","[Soft voice] The lights will turn off soon.","[Soft voice] The lights turn off soon.",["soft voice","turn off soon"],condition="quiet",note="Minor wording difference.",expected="REVIEW"),
 c(19,"No invented sound","Captioning","English","The files are ready for upload.","The files are ready for upload.","[Music] The files are ready for upload.",["files are ready"],["music"],note="Unsupported music cue.",expected="FAIL"),
 c(20,"Audio alert","Captioning","English","Please check your messages.","[Two beeps] Please check your messages.","[Two beeps] Please check your messages.",["two beeps","check your messages"],condition="beeps"),
 c(21,"Hindi appointment","Translation","Hindi","The meeting is at three tomorrow.","बैठक कल तीन बजे है।","बैठक कल तीन बजे है।",["कल","तीन बजे"],note="Hindi target; source is English."),
 c(22,"Hindi delivery","Translation","Hindi","The delivery will arrive on Friday.","डिलीवरी शुक्रवार को आएगी।","डिलीवरी सोमवार को आएगी।",["शुक्रवार"],note="Incorrect day.",expected="FAIL"),
 c(23,"Spanish ticket","Translation","Spanish","Please keep your ticket safe.","Por favor, guarda tu boleto en un lugar seguro.","Por favor guarda tu boleto en un lugar seguro.",["boleto","seguro"]),
 c(24,"Spanish quantity","Translation","Spanish","We need four new chairs.","Necesitamos cuatro sillas nuevas.","Necesitamos cinco sillas nuevas.",["cuatro","sillas"],note="Quantity substitution.",expected="FAIL"),
 c(25,"French schedule","Translation","French","The train leaves at eight.","Le train part à huit heures.","Le train part à huit heures.",["train","huit"]),
 c(26,"French spelling","Translation","French","The office is closed today.","Le bureau est fermé aujourd'hui.","Le bureau est ferme aujourd'hui.",["bureau","aujourd'hui"],note="Accent error is preserved by Unicode normalization.",expected="REVIEW"),
 c(27,"German instruction","Translation","German","Please open the blue folder.","Bitte öffnen Sie den blauen Ordner.","Bitte öffnen Sie den blauen Ordner.",["blauen Ordner"]),
 c(28,"German direction","Translation","German","Turn left at the next corner.","Biegen Sie an der nächsten Ecke links ab.","Biegen Sie an der nächsten Ecke rechts ab.",["links"],note="Changed direction.",expected="FAIL"),
 c(29,"Arabic confirmation","Translation","Arabic","The payment has been received.","تم استلام الدفعة.","تم استلام الدفعة.",["استلام","الدفعة"]),
 c(30,"Arabic time","Translation","Arabic","The store closes at six.","يغلق المتجر الساعة السادسة.","يغلق المتجر الساعة السابعة.",["السادسة"],note="Incorrect closing time.",expected="FAIL"),
]
BY_ID={x.id:x for x in CASES}

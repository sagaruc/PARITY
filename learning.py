"""Verified-template practice, separate from the exploratory percentage assessment.
Difficulty is an authored progression, not a psychometric calibration.
"""
from dataclasses import dataclass
from fractions import Fraction
from engine import parse_number

TOPICS = {'percentages': 'Percentages', 'ratios': 'Ratios', 'algebra': 'Basic algebra'}
LEVELS = ('Foundation', 'Core', 'Stretch')

@dataclass(frozen=True)
class PracticeItem:
    id: str
    topic: str
    level: int
    english: str
    hindi: str
    expected: Fraction
    en_steps: str
    hi_steps: str
    def public(self, language):
        return {'id': self.id, 'topic': self.topic, 'level': self.level,
                'prompt': self.hindi if language == 'Hindi' else self.english,
                'family': f'{self.topic}-L{self.level+1}',
                'review': 'Human language and difficulty review pending'}
    def correct(self, value):
        return parse_number(value) == self.expected
    def explanation(self, language):
        return self.hi_steps if language == 'Hindi' else self.en_steps


def build_bank():
    bank = []
    for i in range(6):
        for level in range(3):
            rate = ((10,50,10,50,10,50), (20,25,30,40,75,20), (12,15,35,45,65,85))[level][i]
            base = ((40,60,80,100,120,140), (150,160,250,120,200,450), (150,240,180,220,300,160))[level][i]
            answer = Fraction(rate * base, 100)
            bank.append(PracticeItem(f'percentages-{level}-{i}', 'percentages', level,
                f'Find {rate}% of {base}.', f'{base} का {rate}% कितना है?', answer,
                f'{rate}% = {rate}/100. Multiply by {base}: ({rate}/100) × {base} = {answer}.',
                f'{rate}% = {rate}/100। इसे {base} से गुणा करें: ({rate}/100) × {base} = {answer}।'))
            a,b = ((1,2),(2,3),(3,5))[level]
            k = i + 2 + level
            x, y = a*k,b*k
            if level == 2:
                bank.append(PracticeItem(f'ratios-{level}-{i}', 'ratios',level,
                    f'Two quantities are in the ratio {a}:{b}. Their sum is {x+y}. Find the first quantity.',
                    f'दो राशियों का अनुपात {a}:{b} है। उनका योग {x+y} है। पहली राशि ज्ञात करें।', Fraction(x),
                    f'Total parts = {a}+{b} = {a+b}. One part = {x+y}/{a+b} = {k}. First quantity = {a} × {k} = {x}.',
                    f'कुल भाग = {a}+{b} = {a+b}। एक भाग = {x+y}/{a+b} = {k}। पहली राशि = {a} × {k} = {x}।'))
            else:
                bank.append(PracticeItem(f'ratios-{level}-{i}', 'ratios',level,
                    f'Two quantities are in the ratio {a}:{b}. The first is {x}. Find the second.',
                    f'दो राशियों का अनुपात {a}:{b} है। पहली राशि {x} है। दूसरी राशि ज्ञात करें।', Fraction(y),
                    f'One part = {x}/{a} = {k}. Second quantity = {b} × {k} = {y}.',
                    f'एक भाग = {x}/{a} = {k}। दूसरी राशि = {b} × {k} = {y}।'))
            sol = i+3
            coef = (1,2+i%3,3+i%3)[level]
            add = (i+2,0,i+4)[level]
            rhs = coef*sol+add
            expression = (f'x + {add}',f'{coef}x',f'{coef}x + {add}')[level]
            bank.append(PracticeItem(f'algebra-{level}-{i}','algebra',level,
                f'Solve for x: {expression} = {rhs}.',f'x का मान ज्ञात करें: {expression} = {rhs}।',Fraction(sol),
                f'Subtract {add} from both sides, then divide by {coef}: x = ({rhs} − {add})/{coef} = {sol}.',
                f'दोनों पक्षों से {add} घटाएँ, फिर {coef} से भाग दें: x = ({rhs} − {add})/{coef} = {sol}।'))
    return tuple(bank)

BANK = build_bank()

class LearningLab:
    TOTAL = 6
    def __init__(self, topic, language, level=0):
        if topic not in TOPICS or language not in ('English','Hindi') or type(level) is not int or level not in range(3):
            raise ValueError('Choose a topic, language and starting level')
        self.topic,self.language,self.level = topic,language,level
        self.history=[]; self.streak=0; self.current=None
        self.choose()
    def choose(self):
        used = {x['id'] for x in self.history}
        self.current = next(q for q in BANK if q.topic==self.topic and q.level==self.level and q.id not in used)
    def answer(self, id, value):
        if self.current is None or id != self.current.id or not isinstance(value,str) or not value.strip() or len(value)>80:
            raise ValueError('Enter a valid response to the current practice question')
        try: correct=self.current.correct(value)
        except (ValueError,ZeroDivisionError): raise ValueError('Enter a number, such as 30 or 30.5')
        q=self.current
        self.streak=self.streak+1 if correct else 0
        if not correct: self.level=max(0,self.level-1)
        elif self.streak>=2: self.level=min(2,self.level+1); self.streak=0
        self.history.append({'id':q.id,'level':q.level,'correct':correct,'expected':str(q.expected),
                             'explanation':q.explanation(self.language),'next_level':self.level})
        self.current=None
        # Require explicit Continue so the learner has time to read the feedback.
    def advance(self):
        if self.current is not None or len(self.history)>=self.TOTAL: raise ValueError('No next practice question')
        self.choose()
    def view(self):
        return {'topic':self.topic,'language':self.language,'level':self.level,'total':self.TOTAL,
                'answered':len(self.history),'correct':sum(x['correct'] for x in self.history),
                'question':self.current.public(self.language) if self.current else None,
                'feedback':self.history[-1] if self.history and self.current is None else None,
                'complete':len(self.history)==self.TOTAL,'history':self.history.copy()}

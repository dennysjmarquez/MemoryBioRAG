"""Local keyboard UI and inert journal. No memory client or transport here."""
import json
import os

CHOICES = {'1': 'would_use', '2': 'would_not_use', '3': 'no_decision'}
NOTICE = 'Tu elección se guarda para el piloto. No crea ni activa un atajo.'


class Journal:
    def __init__(self, path):
        self._file = os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                               'w', encoding='utf-8')
        self.decision = None
        self.stopped = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._file.close()

    def _append(self, event, **fields):
        self._file.write(json.dumps(dict(event=event, **fields)) + '\n')
        self._file.flush()
        os.fsync(self._file.fileno())

    def record(self, choice):
        if self.decision is not None or choice not in CHOICES.values():
            raise ValueError('Invalid or duplicate decision')
        self._append('decision', value=choice)
        self.decision = choice

    def correction(self):
        if self.decision != 'would_use' or self.stopped:
            raise ValueError('No positive decision to correct')
        self._append('correction', value='out_of_scope', stop=True)
        self.stopped = True

    def feedback(self, useful, interruption):
        if self.decision is None or self.stopped or useful not in ('yes', 'no') or interruption not in (0, 1, 2):
            raise ValueError('Invalid feedback')
        self._append('feedback', useful=useful, interruption=interruption)


def show(journal, question, reformulation, evidence, *, read, display):
    display(f'{NOTICE}\nPregunta: {question}\nReformulación: {reformulation}\nRecuerdo: {evidence}')
    choice = read('1 Útil / lo usaría · 2 No lo usaría · 3 Cerrar sin decidir: ')
    if choice not in CHOICES:
        raise ValueError('Choose explicitly; no option is selected by default')
    journal.record(CHOICES[choice])
    useful = {'s': 'yes', 'n': 'no'}.get(read('¿Te ayudó a decidir? s/n: '))
    friction = {'0': 0, '1': 1, '2': 2}.get(read('¿Te interrumpió? 0 nada / 1 algo / 2 mucho: '))
    journal.feedback(useful, friction)
    if choice == '1' and read('Revisa tu decisión: 1 Me equivoqué de alcance / 2 Mantener: ') == '1':
        journal.correction()

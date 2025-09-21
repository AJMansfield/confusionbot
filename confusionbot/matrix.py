import logging
log = logging.getLogger("confusionbot.matrix")
from dataclasses import dataclass

def nan_guard(func):
    nan = float('nan')
    def guarded(*a, **k):
        try:
            return func(*a, **k)
        except ZeroDivisionError:
            return nan
    guarded.__name__ = func.__name__
    return guarded

@dataclass
class ConfusionMatrix:
    tp: int
    """Count of True Positive."""
    tn: int
    """Count of True Negative."""
    fp: int
    """Count of False Positive, i.a. Type I errors."""
    fn: int
    """Count of False Negative, i.a. Type II errors."""

    @property
    @nan_guard
    def ap(self):
        """Total of Actual Positive."""
        return self.tp + self.fn

    @property
    @nan_guard
    def an(self):
        """Total of Actual Negative."""
        return self.fp + self.tn

    @property
    @nan_guard
    def pp(self):
        """Total of Predicted Positive."""
        return self.tp + self.fp

    @property
    @nan_guard
    def pn(self):
        """Total of Predicted Negative."""
        return self.fn + self.tn
    
    @property
    @nan_guard
    def pop(self):
        """Total of All Population."""
        return self.tp + self.fp + self.tn + self.fn

    @property
    @nan_guard
    def tpr(self):
        """True Positive Rate."""
        return self.tp / self.ap
    
    @property
    @nan_guard
    def tnr(self):
        """True Negative Rate."""
        return self.tn / self.an
    
    @property
    @nan_guard
    def fpr(self):
        """False Positive Rate, i.a. Type I error rate."""
        return self.fp / self.an
    
    @property
    @nan_guard
    def fnr(self):
        """False Negative Rate, i.a. Type II error rate."""
        return self.fn / self.ap
    
    @property
    @nan_guard
    def ppv(self):
        """Positive Predictive Value, i.a. precision."""
        return self.tp / self.pp
    
    @property
    @nan_guard
    def npv(self):
        """Negative Predictive Value."""
        return self.tn / self.pn
    
    @property
    @nan_guard
    def fdr(self):
        """False Discovery Rate."""
        return self.fp / self.pp
    
    @property
    @nan_guard
    def fOr(self):
        """False Omission Rate."""
        return self.fn / self.pn
    
    @property
    @nan_guard
    def f1(self):
        """F1 Score. (https://en.wikipedia.org/wiki/F-score)"""
        return 2*self.tp / (2*self.tp + self.fp + self.fn)


    def report(self, title):
        return f"""\
{title}
  Population: {self.pop}
  Confusion Matrix:
              PPos PNeg
    Positive: {self.tp: 4} {self.fn: 4}
    Negative: {self.fp: 4} {self.tn: 4}
  Positive Predictive Value: {self.ppv:%}
  False Positive Rate: {self.fpr:%}
  F1 Score: {self.f1}
"""

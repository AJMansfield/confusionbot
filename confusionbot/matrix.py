from dataclasses import dataclass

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
    def p(self):
        """Total Positive."""
        return self.tp + self.fn

    @property
    def n(self):
        """Total Negative."""
        return self.fp + self.tn

    @property
    def pp(self):
        """Total Predicted Positive."""
        return self.tp + self.fp

    @property
    def pn(self):
        """Total Predicted Negative."""
        return self.fn + self.tn
    
    @property
    def pop(self):
        """Total Population."""
        return self.tp + self.fp + self.tn + self.fn

    @property
    def tpr(self):
        """True Positive Rate."""
        return self.tp / self.p
    
    @property
    def tnr(self):
        """True Negative Rate."""
        return self.tn / self.n
    
    @property
    def fpr(self):
        """False Positive Rate, i.a. Type I error rate."""
        return self.fp / self.n
    
    @property
    def fnr(self):
        """False Negative Rate, i.a. Type II error rate."""
        return self.fn / self.p
    
    @property
    def ppv(self):
        """Positive Predictive Value, i.a. precision."""
        return self.tp / self.pp
    
    @property
    def npv(self):
        """Negative Predictive Value."""
        return self.tn / self.pn
    
    @property
    def fdr(self):
        """False Discovery Rate."""
        return self.fp / self.pp
    
    @property
    def fOr(self):
        """False Omission Rate."""
        return self.fn / self.pn
    
    @property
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

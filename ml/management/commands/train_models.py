from django.core.management.base import BaseCommand, CommandError

from alerts.services import raise_early_warnings
from audit.models import AuditLog
from ml.models import ModelRun
from ml.services import predict_current
from ml.training import run_training


class Command(BaseCommand):
    help = "Train RF, DT, multinomial LR and the LSTM on stored readings, then predict t + h."

    def handle(self, *args, **opts):
        self.stdout.write("Training… (this can take a few minutes)")
        run = run_training()
        AuditLog.record(None, f"model.retrain_{run.status}", run, details={"error": run.error} if run.error else {})
        if run.status != ModelRun.Status.SUCCEEDED:
            raise CommandError(run.error)
        m = run.metrics
        for k, r in m["classifiers"].items():
            t = r["test"]
            self.stdout.write(f"  {r['name']:<40} macro F1 {t['macro_f1']:.3f}  high recall {t['high_recall']:.3f}")
        if m["lstm"].get("available"):
            for key, r in m["lstm"]["per_parameter"].items():
                self.stdout.write(
                    f"  LSTM {key:<10} MAE {r['lstm']['mae']:.3f} (persistence {r['persistence']['mae']:.3f}) {r['unit']}"
                )
        else:
            self.stdout.write(f"  LSTM skipped: {m['lstm'].get('reason')}")
        preds = predict_current(run)
        warnings = raise_early_warnings(preds)
        self.stdout.write(self.style.SUCCESS(f"{run}: {len(preds)} predictions, {len(warnings)} new early warning(s)."))

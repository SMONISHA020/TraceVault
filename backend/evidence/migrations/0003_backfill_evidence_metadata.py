import os

from django.db import migrations


def backfill_metadata(apps, schema_editor):
    Evidence = apps.get_model("evidence", "Evidence")
    for evidence in Evidence.objects.all():
        changed = False
        if evidence.file:
            if not evidence.original_filename:
                evidence.original_filename = os.path.basename(evidence.file.name)
                changed = True
            if evidence.file_size is None and evidence.file.storage.exists(evidence.file.name):
                evidence.file_size = evidence.file.size
                changed = True
        if changed:
            evidence.save(update_fields=["original_filename", "file_size"])


class Migration(migrations.Migration):
    dependencies = [
        ("evidence", "0002_evidence_file_size_evidence_integrity_status_and_more"),
    ]

    operations = [
        migrations.RunPython(backfill_metadata, migrations.RunPython.noop),
    ]

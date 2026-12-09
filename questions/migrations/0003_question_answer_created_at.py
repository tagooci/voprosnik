from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [
        ("questions", "0002_answer_is_correct_answerlike_value_and_more"),
    ]

    operations = [
        # У старых записей точная дата неизвестна. Оставляем её пустой.
        migrations.AddField(
            model_name="question",
            name="created_at",
            field=models.DateTimeField("Создано", editable=False, null=True, db_index=True),
        ),
        migrations.AddField(
            model_name="answer",
            name="created_at",
            field=models.DateTimeField("Создано", editable=False, null=True, db_index=True),
        ),
        migrations.AlterField(
            model_name="question",
            name="created_at",
            field=models.DateTimeField("Создано", default=timezone.now, editable=False, null=True, db_index=True),
        ),
        migrations.AlterField(
            model_name="answer",
            name="created_at",
            field=models.DateTimeField("Создано", default=timezone.now, editable=False, null=True, db_index=True),
        ),
    ]

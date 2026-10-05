from django.db import migrations


def add_comment_user_column(apps, schema_editor):
    Comment = apps.get_model("menu", "Comment")
    db_alias = schema_editor.connection.alias

    existing_columns = {
        column.name
        for column in schema_editor.connection.introspection.get_table_description(
            schema_editor.connection.cursor(),
            Comment._meta.db_table,
        )
    }

    field = Comment._meta.get_field("user")

    if field.column not in existing_columns:
        schema_editor.add_field(Comment, field)


class Migration(migrations.Migration):

    atomic = False

    dependencies = [
        ("menu", "0012_alter_category_description_alter_category_name_and_more"),
    ]

    operations = [
        migrations.RunPython(
            add_comment_user_column,
            migrations.RunPython.noop,
        ),
    ]
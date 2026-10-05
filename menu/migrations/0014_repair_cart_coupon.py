from django.db import migrations


def add_cart_coupon_column(apps, schema_editor):
    Cart = apps.get_model("menu", "Cart")

    existing_columns = {
        column.name
        for column in schema_editor.connection.introspection.get_table_description(
            schema_editor.connection.cursor(),
            Cart._meta.db_table,
        )
    }

    field = Cart._meta.get_field("coupon")

    if field.column not in existing_columns:
        schema_editor.add_field(Cart, field)


class Migration(migrations.Migration):

    atomic = False

    dependencies = [
        ("menu", "0013_add_comment_user_column"),
    ]

    operations = [
        migrations.RunPython(
            add_cart_coupon_column,
            migrations.RunPython.noop,
        ),
    ]
    
"""RLS for Room, Bed, BedAssignment — mirrors patients/0006 pattern."""
from django.db import migrations

RLS_SQL = """
DO $$
DECLARE table_name text;
BEGIN
  FOREACH table_name IN ARRAY ARRAY['patients_room', 'patients_bed', 'patients_bedassignment'] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
    EXECUTE format('ALTER TABLE public.%I FORCE ROW LEVEL SECURITY', table_name);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON public.%I', table_name);
    EXECUTE format('CREATE POLICY tenant_isolation ON public.%I USING (tenant_id = public.rehabyangu_current_tenant_id() OR public.rehabyangu_is_platform_admin()) WITH CHECK (tenant_id = public.rehabyangu_current_tenant_id() OR public.rehabyangu_is_platform_admin())', table_name);
  END LOOP;
END $$;
"""


class Migration(migrations.Migration):
    dependencies = [('patients', '0009_room_bed_assignment')]
    operations = [migrations.RunSQL(RLS_SQL, migrations.RunSQL.noop)]

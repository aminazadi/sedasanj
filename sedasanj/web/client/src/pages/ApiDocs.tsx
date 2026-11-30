import { PageHeader } from "../components/PageHeader";

export default function ApiDocs({ embedded = false }: { embedded?: boolean }) {
  return (
    <div className="space-y-4">
      {embedded ? null : <PageHeader title="مستندات API مشتری" description="قراردادهای احراز هویت، ارسال تماس، گزارش‌ها، وب‌هوک و مدیریت حساب" />}
      <section className="card overflow-hidden !p-0">
        <iframe title="مستندات API مشتری" src="/v1/docs/customer" className="h-[calc(100vh-19rem)] min-h-[520px] w-full" />
      </section>
    </div>
  );
}

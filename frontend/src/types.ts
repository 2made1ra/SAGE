export type ContractFields = {
  document_type: string | null;
  document_number: string | null;
  document_date: string | null;
  supplier_name: string | null;
  customer_name: string | null;
  service_date: string | null;
  amount: string | null;
  vat: string | null;
  valid_until: string | null;
  supplier_inn: string | null;
  supplier_kpp: string | null;
  supplier_bik: string | null;
  supplier_account: string | null;
  customer_inn: string | null;
  customer_kpp: string | null;
  customer_bik: string | null;
  customer_account: string | null;
};

export const FIELD_LABELS: Record<keyof ContractFields, string> = {
  document_type: 'Тип документа',
  document_number: 'Номер документа',
  document_date: 'Дата документа',
  supplier_name: 'Поставщик',
  customer_name: 'Заказчик',
  service_date: 'Дата оказания услуг',
  amount: 'Сумма',
  vat: 'НДС',
  valid_until: 'Действует до',
  supplier_inn: 'ИНН поставщика',
  supplier_kpp: 'КПП поставщика',
  supplier_bik: 'БИК поставщика',
  supplier_account: 'Счёт поставщика',
  customer_inn: 'ИНН заказчика',
  customer_kpp: 'КПП заказчика',
  customer_bik: 'БИК заказчика',
  customer_account: 'Счёт заказчика',
};

export const FIELD_ORDER: (keyof ContractFields)[] = [
  'document_type',
  'document_number',
  'document_date',
  'service_date',
  'valid_until',
  'amount',
  'vat',
  'supplier_name',
  'supplier_inn',
  'supplier_kpp',
  'supplier_bik',
  'supplier_account',
  'customer_name',
  'customer_inn',
  'customer_kpp',
  'customer_bik',
  'customer_account',
];

export type UploadResponse = {
  document_id: string;
  fields: ContractFields;
  summary: string | null;
  partial: boolean;
  source_pages: number;
  document_kind: string;
  source_filename: string;
};

export type SaveRequest = {
  fields: ContractFields;
  summary: string | null;
  document_kind: string;
  source_filename: string | null;
};

export type SaveResponse = { id: number };

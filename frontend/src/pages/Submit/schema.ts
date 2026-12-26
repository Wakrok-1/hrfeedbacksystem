import { z } from "zod";
import type { Category } from "@/types/complaint";

const categoryDataSchema = z.object({
  issue_type: z.string().optional(),
  others_detail: z.string().max(500).optional(),
  incident_date: z.string().optional(),
  time_period: z.string().optional(),
  specific_time: z.string().max(50).optional(),
  transport_category: z.string().optional(),
  sub_issue: z.string().optional(),
  driver_name: z.string().max(150).optional(),
  vehicle_plate: z.string().max(20).optional(),
  transport_company: z.string().optional(),
});

const complaintFormSchema = z.object({
  // Personal info
  submitter_name: z.string().trim().min(2, "Full name is required / Nama penuh diperlukan").max(150),
  submitter_employee_id: z.string().trim().min(1, "Employee ID is required / ID pekerja diperlukan").max(50),
  submitter_email: z.string().trim().email("Invalid email / E-mel tidak sah").optional().or(z.literal("")),
  submitter_phone: z.string().trim().max(30, "Too long / Terlalu panjang").optional(),
  plant: z.enum(["P1", "P2", "BK"], { required_error: "Please select a plant / Sila pilih kilang" }),

  // Description
  description: z
    .string()
    .trim()
    .min(10, "Please describe the issue (min 10 characters) / Sila terangkan masalah (sekurang-kurangnya 10 aksara)")
    .max(1000, "Maximum 1000 characters / Maksimum 1000 aksara"),

  // Which of these are needed depends on the category, see NEEDED
  category_data: categoryDataSchema,
});

export type ComplaintFormValues = z.infer<typeof complaintFormSchema>;
export type CategoryField = keyof ComplaintFormValues["category_data"];

const NEEDED: Record<Category, CategoryField[]> = {
  Canteen: ["issue_type", "incident_date", "time_period"],
  Locker: ["issue_type"],
  ESD: [],
  Transportation: ["transport_category", "sub_issue", "transport_company"],
};

export function schemaFor(category: Category) {
  // Checked on this part alone. On the whole form, zod would wait until the name and plant are right.
  const answers = categoryDataSchema.superRefine((data, ctx) => {
    const need = (field: CategoryField) => {
      if (!data[field]?.trim()) {
        ctx.addIssue({ code: "custom", path: [field], message: "Please fill this in / Sila isi" });
      }
    };
    NEEDED[category].forEach(need);
    if ((data.sub_issue ?? data.issue_type)?.startsWith("Others")) need("others_detail");
  });
  return complaintFormSchema.extend({ category_data: answers });
}

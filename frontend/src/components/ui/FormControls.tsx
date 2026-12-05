import React from "react";
import { Typography } from "./Typography";

export interface InputProps {
  label: string;
  name: string;
  value: string | number;
  onChange: (value: string) => void;
  type?: "text" | "email" | "password" | "number" | "url" | "date";
  placeholder?: string;
  required?: boolean;
  min?: number;
  max?: number;
  step?: number;
  disabled?: boolean;
}

export const Input: React.FC<InputProps> = React.memo(
  ({
    label,
    name,
    value,
    onChange,
    type = "text",
    placeholder,
    required = false,
    min,
    max,
    step,
    disabled = false,
  }) => (
    <label className="ui-field">
      <Typography variant="caption" tone="secondary" as="span">
        {label}
      </Typography>
      <input
        className="ui-input"
        name={name}
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        required={required}
        min={min}
        max={max}
        step={step}
        disabled={disabled}
      />
    </label>
  )
);
Input.displayName = "Input";

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectProps {
  label: string;
  name: string;
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
  required?: boolean;
  disabled?: boolean;
}

export const Select: React.FC<SelectProps> = React.memo(
  ({ label, name, value, options, onChange, required = false, disabled = false }) => (
    <label className="ui-field">
      <Typography variant="caption" tone="secondary" as="span">
        {label}
      </Typography>
      <select
        className="ui-select"
        name={name}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        required={required}
        disabled={disabled}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </label>
  )
);
Select.displayName = "Select";

export interface CheckboxProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export const Checkbox: React.FC<CheckboxProps> = React.memo(({ label, checked, onChange }) => (
  <label className="ui-checkbox-row">
    <input
      type="checkbox"
      checked={checked}
      onChange={(e) => onChange(e.target.checked)}
    />
    <Typography variant="body" tone="secondary" as="span">
      {label}
    </Typography>
  </label>
));
Checkbox.displayName = "Checkbox";

export interface FileUploadButtonProps {
  label: string;
  accept?: string;
  multiple?: boolean;
  onFilesSelected: (files: FileList) => void;
}

export const FilePickerField: React.FC<FileUploadButtonProps> = React.memo(
  ({ label, accept = "image/*", multiple = true, onFilesSelected }) => (
    <label className="ui-field">
      <Typography variant="caption" tone="secondary" as="span">
        {label}
      </Typography>
      <input
        className="ui-input"
        type="file"
        accept={accept}
        multiple={multiple}
        onChange={(e) => {
          if (e.target.files && e.target.files.length > 0) {
            onFilesSelected(e.target.files);
          }
        }}
      />
    </label>
  )
);
FilePickerField.displayName = "FilePickerField";

/** Form selector options (configuration metadata only — no dummy incidents or logs). */
export const AFFECTED_SERVICES = [
  'Payment API',
  'Database',
  'Pipeline',
  'Authentication',
  'Cloud Service',
  'Storage',
  'Network',
];

export const ENVIRONMENTS = ['Development', 'Testing', 'Staging', 'Production'];

export const PRIORITIES = ['Low', 'Medium', 'High', 'Critical'];

export const SEVERITY_FILTERS = ['All', 'Critical', 'Warning', 'Info', 'Low'];

export const STATUS_FILTERS = ['All', 'Pending', 'Investigating', 'Investigated', 'Critical', 'Resolved'];

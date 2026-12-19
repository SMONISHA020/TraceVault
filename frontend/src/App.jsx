
import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
  useNavigate,
} from "react-router-dom";

import API, { ensureCsrfCookie } from "./services/api";
import "./App.css";

// ==============================
// DASHBOARD PAGE
// ==============================

function Dashboard() {
  const [stats, setStats] = useState({
    cases: 0,
    evidence: 0,
    timeline: 0,
    audit: 0,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [cases, evidence, timeline, audit] =
          await Promise.all([
            API.get("cases/"),
            API.get("evidence/"),
            API.get("timeline/"),
            API.get("audit/"),
          ]);

        setStats({
          cases: cases.data.length,
          evidence: evidence.data.length,
          timeline: timeline.data.length,
          audit: audit.data.length,
        });
      } catch (err) {
        console.error("Dashboard API error:", err);
        setError("Unable to load dashboard statistics.");
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
  }, []);

  return (
    <div>
      <h1>Dashboard</h1>

      <p>
        Welcome to TraceVault Digital Evidence Platform.
      </p>

      {loading ? (
        <p>Loading statistics...</p>
      ) : error ? (
        <p className="error-message">{error}</p>
      ) : (
        <div className="stats">

          <div className="stat-card">
            <h3>Total Cases</h3>
            <h2>{stats.cases}</h2>
          </div>

          <div className="stat-card">
            <h3>Evidence Records</h3>
            <h2>{stats.evidence}</h2>
          </div>

          <div className="stat-card">
            <h3>Timeline Events</h3>
            <h2>{stats.timeline}</h2>
          </div>

          <div className="stat-card">
            <h3>Audit Logs</h3>
            <h2>{stats.audit}</h2>
          </div>

        </div>
      )}
    </div>
  );
}


// ==============================
// CASE MANAGEMENT PAGE
// ==============================

function CasesPage({ user }) {
  const [cases, setCases] = useState([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [investigator, setInvestigator] = useState("");
  const [investigators, setInvestigators] = useState([]);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [dateError, setDateError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [selectedCaseDetails, setSelectedCaseDetails] = useState(null);

  const [formData, setFormData] = useState({
    case_number: "",
    title: "",
    description: "",
    investigator_name: "",
    status: "open",
  });

  // Fetch all cases
  const fetchCases = async (filters = {}) => {
    try {
      setLoading(true);
      setError("");
      const response = await API.get("cases/", {
        params: {
          search: filters.search || undefined,
          status: filters.status || undefined,
          investigator: filters.investigator || undefined,
          start_date: filters.startDate || undefined,
          end_date: filters.endDate || undefined,
        },
      });
      setCases(response.data.results || response.data);

    } catch (err) {
      console.error("Cases API error:", err);

      setError(
        err.response?.data?.detail || "Unable to load cases. Please check your login."
      );

    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    API.get("cases/investigators/")
      .then((response) => setInvestigators(response.data))
      .catch((err) => console.error("Investigators API error:", err));
  }, []);

  useEffect(() => {
    if (startDate && endDate && endDate < startDate) {
      setDateError("End date cannot be earlier than start date.");
      return;
    }
    setDateError("");
    const timeout = window.setTimeout(() => {
      fetchCases({ search, status, investigator, startDate, endDate });
    }, 300);
    return () => window.clearTimeout(timeout);
  }, [search, status, investigator, startDate, endDate]);

  const clearFilters = () => {
    setSearch("");
    setStatus("");
    setInvestigator("");
    setStartDate("");
    setEndDate("");
  };

  // Handle form input changes
  const handleChange = (e) => {
    const { name, value } = e.target;

    setFormData((previousData) => ({
      ...previousData,
      [name]: value,
    }));
  };

  const openCreate = () => {
    setEditingId(null);
    setFormData({
      case_number: "",
      title: "",
      description: "",
      investigator_name: "",
      status: "open",
    });
    setShowForm(true);
  };

  const openEdit = (item) => {
    setEditingId(item.id);
    setFormData({
      case_number: item.case_number,
      title: item.title,
      description: item.description || "",
      investigator_name: item.investigator_name,
      status: item.status,
    });
    setShowForm(true);
  };

  const handleSaveCase = async (e) => {
    e.preventDefault();

    setSaving(true);

    try {
      if (editingId) {
        await API.patch(`cases/${editingId}/`, formData);
        alert("Case updated successfully!");
      } else {
        await API.post("cases/", formData);
        alert("Case created successfully!");
      }

      setFormData({
        case_number: "",
        title: "",
        description: "",
        investigator_name: "",
        status: "open",
      });

      setShowForm(false);
      setEditingId(null);

      // Refresh the cases table
      await fetchCases();

    } catch (err) {
      console.error("Create case error:", err);

      if (err.response?.data) {
        alert(
          "Unable to save case:\n" +
          JSON.stringify(err.response.data)
        );
      } else {
        alert("Unable to save case. Please try again.");
      }

    } finally {
      setSaving(false);
    }
  };

  const handleDeleteCase = async (item) => {
    if (!window.confirm(`Delete case "${item.case_number} - ${item.title}"?`)) return;
    try {
      await API.delete(`cases/${item.id}/`);
      await fetchCases();
    } catch (err) {
      alert(err.response?.data?.detail || "Unable to delete case.");
    }
  };

  return (
    <div className="page-container">

      <h1>Case Management</h1>

      <p className="page-description">
        View and manage digital investigation cases.
      </p>

      {/* Section Header */}

      <div className="section-header">

        <h2>Investigation Records</h2>

        {user?.role !== "viewer" && (
          <button
            className="create-button"
            onClick={() => showForm ? setShowForm(false) : openCreate()}
          >
            {showForm ? "Cancel" : "+ New Case"}
          </button>
        )}

      </div>


      {/* Create Case Form */}

      {user?.role !== "viewer" && showForm && (
        <form
          className="case-form"
          onSubmit={handleSaveCase}
        >

          <h2>{editingId ? "Edit Investigation" : "Create New Investigation"}</h2>

          <label>Case Number</label>

          <input
            type="text"
            name="case_number"
            placeholder="Example: TV-2026-002"
            value={formData.case_number}
            onChange={handleChange}
            required
          />

          <label>Case Title</label>

          <input
            type="text"
            name="title"
            placeholder="Enter investigation title"
            value={formData.title}
            onChange={handleChange}
            required
          />

          <label>Description</label>

          <textarea
            name="description"
            placeholder="Enter case description"
            value={formData.description}
            onChange={handleChange}
          />

          <label>Investigator Name</label>

          <input
            type="text"
            name="investigator_name"
            placeholder="Enter investigator name"
            value={formData.investigator_name}
            onChange={handleChange}
            required
          />

          <label>Case Status</label>

          <select
            name="status"
            value={formData.status}
            onChange={handleChange}
          >
            <option value="open">Open</option>
            <option value="in_progress">In Progress</option>
            <option value="closed">Closed</option>
          </select>

          <button
            type="submit"
            className="create-button"
            disabled={saving}
          >
            {saving ? "Saving..." : "Save Case"}
          </button>

        </form>
      )}

      <div className="case-filters">
        <label>
          Search
          <input type="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Case number, title, or investigator" />
        </label>
        <label>
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="pending">Pending</option>
            <option value="closed">Closed</option>
          </select>
        </label>
        <label>
          Investigator
          <select value={investigator} onChange={(e) => setInvestigator(e.target.value)}>
            <option value="">All Investigators</option>
            {investigators.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
        </label>
        <label>
          Start date
          <input type="date" value={startDate} max={endDate || undefined} onChange={(e) => setStartDate(e.target.value)} />
        </label>
        <label>
          End date
          <input type="date" value={endDate} min={startDate || undefined} onChange={(e) => setEndDate(e.target.value)} />
        </label>
        <button type="button" className="clear-filter-button" onClick={clearFilters}>Clear Filters</button>
      </div>
      {dateError && <p className="error-message">{dateError}</p>}

      {/* Loading */}
      {loading && <p>Loading cases...</p>}
      {/* Error */}
      {error && (
        <p className="error-message">{error}</p>
      )}
      {!loading && !error && (
        <p className="record-count">{cases.length} {cases.length === 1 ? "case" : "cases"} displayed</p>
      )}
      {!loading && !error && cases.length === 0 && (
        <p>No cases match the selected filters.</p>
      )}

      {!loading && !error && cases.length > 0 && (

        <div className="table-container">

          <table className="data-table">

            <thead>
              <tr>
                <th>Case Number</th>
                <th>Title</th>
                <th>Investigator</th>
                <th>Status</th>
                <th>Created</th>
                {user?.role !== "viewer" && <th>Actions</th>}
              </tr>
            </thead>

            <tbody>

              {cases.map((item) => (

                <tr key={item.id}>

                  <td>{item.case_number}</td>

                  <td>{item.title}</td>

                  <td>{item.investigator_name}</td>

                  <td>
                    <span
                      className={`status ${item.status}`}
                    >
                      {item.status === "in_progress" ? "Pending" : item.status}
                    </span>
                  </td>

                  <td>
                    {new Date(
                      item.created_at
                    ).toLocaleDateString()}
                  </td>
                  {user?.role !== "viewer" && (
                    <td className="case-actions">
                      <button type="button" className="clear-filter-button" onClick={() => setSelectedCaseDetails(item)}>Details</button>
                      <button type="button" className="clear-filter-button" onClick={() => openEdit(item)}>Edit</button>
                      {user?.role === "admin" && (
                        <button type="button" className="delete-button" onClick={() => handleDeleteCase(item)}>Delete</button>
                      )}
                    </td>
                  )}

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}

      {selectedCaseDetails && (
        <div className="evidence-modal-backdrop" role="presentation" onClick={() => setSelectedCaseDetails(null)}>
          <div className="evidence-modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="section-header">
              <h2>Case Details</h2>
              <button type="button" className="clear-filter-button" onClick={() => setSelectedCaseDetails(null)}>Close</button>
            </div>
            <dl className="evidence-details">
              <dt>Case number</dt><dd>{selectedCaseDetails.case_number}</dd>
              <dt>Title</dt><dd>{selectedCaseDetails.title}</dd>
              <dt>Description</dt><dd>{selectedCaseDetails.description || "No description provided."}</dd>
              <dt>Assigned investigator name</dt><dd>{selectedCaseDetails.investigator_name}</dd>
              <dt>Status</dt><dd>{selectedCaseDetails.status}</dd>
              <dt>Created</dt><dd>{new Date(selectedCaseDetails.created_at).toLocaleString()}</dd>
            </dl>
          </div>
        </div>
      )}

    </div>
  );
}


 // ==============================
 // EVIDENCE MANAGEMENT PAGE
 // ==============================


function EvidencePage({ user }) {
  const [evidence, setEvidence] = useState([]);
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [search, setSearch] = useState("");
  const [filenameSearch, setFilenameSearch] = useState("");
  const [caseFilter, setCaseFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [uploadDate, setUploadDate] = useState("");
  const [selectedEvidence, setSelectedEvidence] = useState(null);
  const [verification, setVerification] = useState({});
  const [hashCalculating, setHashCalculating] = useState({});
  const [downloadError, setDownloadError] = useState("");

  const [formData, setFormData] = useState({
    case: "",
    title: "",
    evidence_type: "document",
    description: "",
    file: null,
  });

  const fetchData = async (filters = {}) => {
    try {
      setLoading(true);
      const [evidenceResponse, casesResponse] = await Promise.all([
        API.get("evidence/", {
          params: {
            search: filters.search || undefined,
            filename: filters.filename || undefined,
            case: filters.case || undefined,
            evidence_type: filters.evidenceType || undefined,
            upload_date: filters.uploadDate || undefined,
          },
        }),
        API.get("cases/"),
      ]);
      setEvidence(evidenceResponse.data.results || evidenceResponse.data);
      setCases(
        casesResponse.data.results || casesResponse.data
      );
      setError("");
    } catch (err) {
      console.error("Evidence loading error:", err);
      setError("Unable to load evidence or cases.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      fetchData({ search, filename: filenameSearch, case: caseFilter, evidenceType: typeFilter, uploadDate });
    }, 300);
    return () => window.clearTimeout(timeout);
  }, [search, filenameSearch, caseFilter, typeFilter, uploadDate]);

  const clearFilters = () => {
    setSearch("");
    setFilenameSearch("");
    setCaseFilter("");
    setTypeFilter("");
    setUploadDate("");
  };

  const handleChange = (e) => {
    const { name, value, files } = e.target;

    setFormData((previous) => ({
      ...previous,
      [name]: files ? files[0] : value,
    }));
  };

  const handleUpload = async (e) => {
    e.preventDefault();

    setSaving(true);
    setError("");
    setSuccess("");

    try {
      const uploadData = new FormData();

      uploadData.append("case", formData.case);
      uploadData.append("title", formData.title);
      uploadData.append("evidence_type", formData.evidence_type);
      uploadData.append("description", formData.description);

      if (formData.file) {
        uploadData.append("file", formData.file);
      }

      await API.post("evidence/", uploadData);

      setSuccess("Evidence uploaded successfully!");

      setFormData({
        case: "",
        title: "",
        evidence_type: "document",
        description: "",
        file: null,
      });

      e.target.reset();

      await fetchData();

    } catch (err) {
      console.error("Evidence upload error:", err);

      setError(
        JSON.stringify(
          err.response?.data || "Unable to upload evidence."
        )
      );
    } finally {
      setSaving(false);
    }
  };

const handleVerify = async (evidenceId) => {
  try {
    const response = await API.get(`evidence/${evidenceId}/verify/`);
    setVerification((previous) => ({ ...previous, [evidenceId]: response.data }));
  } catch (err) {
    console.error("Verification error:", err);
    setError("Unable to verify evidence integrity.");
  }
};

const handleDownload = async (item) => {
  setDownloadError("");
  try {
    const response = await API.get(`evidence/${item.id}/download/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(response.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = item.original_filename || "evidence";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    console.error("Evidence download error:", err);
    setDownloadError(
      err.response?.status === 404
        ? "Stored evidence file cannot be found."
        : "Unable to download evidence."
    );
  }
};

const copyHash = async (hash) => {
  if (!hash) return;
  await navigator.clipboard.writeText(hash);
  setSuccess("SHA-256 hash copied.");
};

const handleBackfillHash = async (evidenceId) => {
  setHashCalculating((previous) => ({ ...previous, [evidenceId]: true }));
  try {
    const response = await API.post(`evidence/${evidenceId}/backfill_hash/`);
    if (response.data.status === "hash_backfilled") {
      setSuccess("SHA-256 hash calculated successfully.");
    } else if (response.data.status === "file_missing") {
      setError(response.data.message || "Stored evidence file cannot be found.");
    } else {
      setSuccess("Existing SHA-256 hash retained.");
    }
    await fetchData({ search, filename: filenameSearch, case: caseFilter, evidenceType: typeFilter, uploadDate });
  } catch (err) {
    console.error("Hash backfill error:", err);
    setError("Unable to calculate missing hash.");
  } finally {
    setHashCalculating((previous) => ({ ...previous, [evidenceId]: false }));
  }
};

  return (
    <div className="page-container">

      <h1>Evidence Management</h1>

      <p className="page-description">
        Upload and manage digital investigation evidence.
      </p>

      {user?.role !== "viewer" && (
        <>
      <div className="section-header">
        <h2>Upload New Evidence</h2>
      </div>

      <form
        className="case-form"
        onSubmit={handleUpload}
      >

        <label>Investigation Case</label>

        <select
          name="case"
          value={formData.case}
          onChange={handleChange}
          required
        >
          <option value="">Select a case</option>

          {cases.map((item) => (
            <option key={item.id} value={item.id}>
              {item.case_number} - {item.title}
            </option>
          ))}
        </select>

        <label>Evidence Title</label>

        <input
          type="text"
          name="title"
          placeholder="Enter evidence title"
          value={formData.title}
          onChange={handleChange}
          required
        />

        <label>Evidence Type</label>

        <select
          name="evidence_type"
          value={formData.evidence_type}
          onChange={handleChange}
          required
        >
          <option value="image">Image</option>
          <option value="document">Document</option>
          <option value="chat">Chat Export</option>
          <option value="email">Email</option>
          <option value="call_log">Call Log</option>
          <option value="other">Other</option>
        </select>

        <label>Description</label>

        <textarea
          name="description"
          placeholder="Describe the evidence"
          value={formData.description}
          onChange={handleChange}
        />

        <label>Select Evidence File</label>

        <input
          type="file"
          name="file"
          onChange={handleChange}
          required
        />

        <button
          type="submit"
          className="create-button"
          disabled={saving || cases.length === 0}
        >
          {saving ? "Uploading..." : "Upload Evidence"}
        </button>

      </form>
        </>
      )}

      {success && (
        <p className="success-message">{success}</p>
      )}

      {error && (
        <p className="error-message">{error}</p>
      )}

      <div className="section-header">
        <h2>Evidence Records</h2>

        <span className="record-count">
          {evidence.length} {evidence.length === 1 ? "record" : "records"} displayed
        </span>
      </div>

      <div className="case-filters evidence-filters">
        <label>Search title<input type="search" value={search} onChange={(e) => setSearch(e.target.value)} /></label>
        <label>Filename<input type="search" value={filenameSearch} onChange={(e) => setFilenameSearch(e.target.value)} /></label>
        <label>Case<select value={caseFilter} onChange={(e) => setCaseFilter(e.target.value)}>
          <option value="">All Cases</option>
          {cases.map((item) => <option key={item.id} value={item.id}>{item.case_number}</option>)}
        </select></label>
        <label>Evidence type<select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All Types</option>
          <option value="image">Image</option>
          <option value="document">Document</option>
          <option value="chat">Chat Export</option>
          <option value="email">Email</option>
          <option value="call_log">Call Log</option>
          <option value="other">Other</option>
        </select></label>
        <label>Upload date<input type="date" value={uploadDate} onChange={(e) => setUploadDate(e.target.value)} /></label>
        <button type="button" className="clear-filter-button" onClick={clearFilters}>Clear Filters</button>
      </div>

      {loading ? (
        <p>Loading evidence records...</p>
      ) : (
        <div className="table-container">

          <table className="data-table">

            <thead>
              <tr>
                <th>Evidence Title</th>
                <th>Type</th>
                <th>Case ID</th>
                <th>Uploaded At</th>
                <th>File Hash</th>
                <th>Integrity Check</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              {evidence.length > 0 ? (
                evidence.map((item) => (
                  <tr key={item.id}>
                    <td>{item.title}</td>
                    <td>{item.evidence_type}</td>
                    <td>{item.case}</td>
                    <td>
                      {item.uploaded_at
                        ? new Date(item.uploaded_at).toLocaleString()
                        : "N/A"}
                    </td>
                    <td>
                      {item.file_hash
                        ? item.file_hash.substring(0, 16) + "..."
                        : "Not calculated"}
                      {!item.file_hash && user?.role !== "viewer" && (
                        <button
                          type="button"
                          className="clear-filter-button"
                          onClick={() => handleBackfillHash(item.id)}
                          disabled={!!hashCalculating[item.id]}
                        >
                          {hashCalculating[item.id] ? "Calculating..." : "Calculate Hash"}
                        </button>
                      )}
                    </td>
                    <td>
                      {user?.role !== "viewer" && <button className="create-button" onClick={() => handleVerify(item.id)}>Verify</button>}
                      {verification[item.id] && (
                        <p className={verification[item.id].status === "verified" ? "success-message" : "error-message"}>
                          {verification[item.id].message}
                        </p>
                      )}
                    </td>
                    <td>
                      <button type="button" className="clear-filter-button" onClick={() => setSelectedEvidence(item)}>Details</button>
                      {user?.role !== "viewer" && <button type="button" className="clear-filter-button" onClick={() => handleDownload(item)}>Download</button>}
                    </td>

                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7">
                    No evidence records match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>

          </table>

        </div>
      )}
      {downloadError && <p className="error-message">{downloadError}</p>}

      {selectedEvidence && (
        <div className="evidence-modal-backdrop" role="presentation" onClick={() => setSelectedEvidence(null)}>
          <div className="evidence-modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="section-header">
              <h2>Evidence Details</h2>
              <button type="button" className="clear-filter-button" onClick={() => setSelectedEvidence(null)}>Close</button>
            </div>
            <dl className="evidence-details">
              <dt>Title</dt><dd>{selectedEvidence.title}</dd>
              <dt>Original filename</dt><dd>{selectedEvidence.original_filename || "Unavailable"}</dd>
              <dt>Evidence type</dt><dd>{selectedEvidence.evidence_type}</dd>
              <dt>Description</dt><dd>{selectedEvidence.description || "None"}</dd>
              <dt>Associated case</dt><dd>{selectedEvidence.case_number || selectedEvidence.case}</dd>
              <dt>File size</dt><dd>{selectedEvidence.file_size ? `${selectedEvidence.file_size.toLocaleString()} bytes` : "Unavailable"}</dd>
              <dt>Upload date</dt><dd>{selectedEvidence.uploaded_at ? new Date(selectedEvidence.uploaded_at).toLocaleString() : "Unavailable"}</dd>
              <dt>Uploaded by</dt><dd>{selectedEvidence.uploaded_by_name || "Unavailable"}</dd>
              <dt>Integrity status</dt><dd>{selectedEvidence.integrity_status || "Not checked"}</dd>
              <dt>SHA-256</dt>
              <dd className="hash-detail">
                <code>{selectedEvidence.file_hash || "Not calculated"}</code>
                {selectedEvidence.file_hash && <button type="button" className="clear-filter-button" onClick={() => copyHash(selectedEvidence.file_hash)}>Copy</button>}
              </dd>
            </dl>
          </div>
        </div>
      )}

    </div>
  );
}


function TimelinePage({ user }) {
  const emptyForm = { case: "", evidence: "", title: "", description: "", event_timestamp: "", source: "", category: "other" };
  const [events, setEvents] = useState([]);
  const [cases, setCases] = useState([]);
  const [evidence, setEvidence] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState(emptyForm);
  const [titleSearch, setTitleSearch] = useState("");
  const [descriptionSearch, setDescriptionSearch] = useState("");
  const [sourceSearch, setSourceSearch] = useState("");
  const [caseFilter, setCaseFilter] = useState("");
  const [evidenceFilter, setEvidenceFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [startFilter, setStartFilter] = useState("");
  const [endFilter, setEndFilter] = useState("");
  const [sortDirection, setSortDirection] = useState("asc");
  const [selectedEvent, setSelectedEvent] = useState(null);

  const categories = [
    ["evidence_collection", "Evidence Collection"],
    ["evidence_upload", "Evidence Upload"],
    ["evidence_examination", "Evidence Examination"],
    ["evidence_verification", "Evidence Verification"],
    ["communication", "Communication"],
    ["investigation_activity", "Investigation Activity"],
    ["other", "Other"],
  ];

  const fetchData = async (filters = {}) => {
    try {
      setLoading(true);
      const [eventsRes, casesRes, evidenceRes] = await Promise.all([
        API.get("timeline/", { params: {
          title: filters.title || undefined,
          description: filters.description || undefined,
          source: filters.source || undefined,
          case: filters.case || undefined,
          evidence: filters.evidence || undefined,
          category: filters.category || undefined,
          start: filters.start || undefined,
          end: filters.end || undefined,
        } }),
        API.get("cases/"),
        API.get("evidence/"),
      ]);
      setEvents(eventsRes.data.results || eventsRes.data);
      setCases(casesRes.data.results || casesRes.data);
      setEvidence(evidenceRes.data.results || evidenceRes.data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load timeline information.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (startFilter && endFilter && new Date(endFilter) < new Date(startFilter)) return;
    const timeout = window.setTimeout(() => {
      fetchData({ title: titleSearch, description: descriptionSearch, source: sourceSearch, case: caseFilter, evidence: evidenceFilter, category: categoryFilter, start: startFilter, end: endFilter });
    }, 300);
    return () => window.clearTimeout(timeout);
  }, [titleSearch, descriptionSearch, sourceSearch, caseFilter, evidenceFilter, categoryFilter, startFilter, endFilter]);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((previous) => ({ ...previous, [name]: value, ...(name === "case" ? { evidence: "" } : {}) }));
  };

  const openCreate = () => {
    setEditingId(null);
    setFormData(emptyForm);
    setShowForm(true);
  };

  const openEdit = (event) => {
    setEditingId(event.id);
    setFormData({
      case: String(event.case),
      evidence: event.evidence ? String(event.evidence) : "",
      title: event.title,
      description: event.description || "",
      event_timestamp: event.event_timestamp ? event.event_timestamp.slice(0, 16) : "",
      source: event.source || "",
      category: event.category || "other",
    });
    setShowForm(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const payload = {
        ...formData,
        evidence: formData.evidence || null,
        event_timestamp: new Date(formData.event_timestamp).toISOString(),
      };
      if (editingId) await API.put(`timeline/${editingId}/`, payload);
      else await API.post("timeline/", payload);
      setSuccess(editingId ? "Timeline event updated successfully!" : "Timeline event created successfully!");
      setShowForm(false);
      setEditingId(null);
      setFormData(emptyForm);
      await fetchData();
    } catch (err) {
      setError(JSON.stringify(err.response?.data || "Unable to save timeline event."));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (event) => {
    if (!window.confirm(`Delete timeline event "${event.title}"? This cannot be undone.`)) return;
    try {
      await API.delete(`timeline/${event.id}/`);
      setSuccess("Timeline event deleted successfully!");
      await fetchData();
    } catch (err) {
      setError(JSON.stringify(err.response?.data || "Unable to delete timeline event."));
    }
  };

  const clearFilters = () => {
    setTitleSearch("");
    setDescriptionSearch("");
    setSourceSearch("");
    setCaseFilter("");
    setEvidenceFilter("");
    setCategoryFilter("");
    setStartFilter("");
    setEndFilter("");
  };

  const sortedEvents = [...events].sort((a, b) => {
    const difference = new Date(a.event_timestamp) - new Date(b.event_timestamp);
    return sortDirection === "asc" ? difference : -difference;
  });

  const categoryLabel = (value) => categories.find(([key]) => key === value)?.[1] || "Other";

  return (
    <div className="page-container">
      <h1>Timeline Reconstruction</h1>
      <p className="page-description">Create and manage chronological investigation events.</p>
      <div className="section-header">
        <h2>Investigation Events</h2>
        {user?.role !== "viewer" && <button className="create-button" onClick={() => showForm ? setShowForm(false) : openCreate()}>{showForm ? "Cancel" : "+ Add Event"}</button>}
      </div>

      {user?.role !== "viewer" && showForm && (
        <form className="case-form" onSubmit={handleSave}>
          <h2>{editingId ? "Edit Timeline Event" : "Create Timeline Event"}</h2>
          <label>Investigation Case</label>
          <select name="case" value={formData.case} onChange={handleChange} required>
            <option value="">Select a case</option>
            {cases.map((item) => <option key={item.id} value={item.id}>{item.case_number} - {item.title}</option>)}
          </select>
          <label>Related Evidence (Optional)</label>
          <select name="evidence" value={formData.evidence} onChange={handleChange}>
            <option value="">No evidence linked</option>
            {evidence.filter((item) => String(item.case) === String(formData.case)).map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
          </select>
          <label>Event Category</label>
          <select name="category" value={formData.category} onChange={handleChange} required>
            {categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <label>Event Title</label>
          <input type="text" name="title" value={formData.title} onChange={handleChange} required />
          <label>Description</label>
          <textarea name="description" value={formData.description} onChange={handleChange} />
          <label>Event Date and Time</label>
          <input type="datetime-local" name="event_timestamp" value={formData.event_timestamp} onChange={handleChange} required />
          <label>Event Source</label>
          <input type="text" name="source" value={formData.source} onChange={handleChange} />
          <button type="submit" className="create-button" disabled={saving}>{saving ? "Saving..." : "Save Event"}</button>
        </form>
      )}
      {success && <p className="success-message">{success}</p>}
      {error && <p className="error-message">{error}</p>}

      <div className="timeline-filters case-filters">
        <label>Title<input type="search" value={titleSearch} onChange={(e) => setTitleSearch(e.target.value)} /></label>
        <label>Description<input type="search" value={descriptionSearch} onChange={(e) => setDescriptionSearch(e.target.value)} /></label>
        <label>Source<input type="search" value={sourceSearch} onChange={(e) => setSourceSearch(e.target.value)} /></label>
        <label>Case<select value={caseFilter} onChange={(e) => setCaseFilter(e.target.value)}><option value="">All Cases</option>{cases.map((item) => <option key={item.id} value={item.id}>{item.case_number}</option>)}</select></label>
        <label>Evidence<select value={evidenceFilter} onChange={(e) => setEvidenceFilter(e.target.value)}><option value="">All Evidence</option>{evidence.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
        <label>Category<select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}><option value="">All Categories</option>{categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
        <label>Start date/time<input type="datetime-local" value={startFilter} onChange={(e) => setStartFilter(e.target.value)} /></label>
        <label>End date/time<input type="datetime-local" value={endFilter} min={startFilter || undefined} onChange={(e) => setEndFilter(e.target.value)} /></label>
        <button type="button" className="clear-filter-button" onClick={clearFilters}>Clear Filters</button>
      </div>

      <div className="section-header">
        <h2>Chronological Timeline</h2>
        <label>Sort
          <select value={sortDirection} onChange={(e) => setSortDirection(e.target.value)}>
            <option value="asc">Oldest first</option>
            <option value="desc">Newest first</option>
          </select>
        </label>
        <span className="record-count">{events.length} {events.length === 1 ? "event" : "events"}</span>
      </div>

      {loading ? <p>Loading timeline events...</p> : (
        <div className="visual-timeline">
          {sortedEvents.length > 0 ? sortedEvents.map((event, index) => (
            <div className={`timeline-item category-${event.category || "other"}`} key={event.id}>
              <div className="timeline-marker"><span>{index + 1}</span></div>
              <div className="timeline-card">
                <div className="timeline-card-header">
                  <h3>{event.title}</h3>
                  <span className="timeline-category">{categoryLabel(event.category)}</span>
                  <span className="timeline-date">{new Date(event.event_timestamp).toLocaleString()}</span>
                </div>
                <p className="timeline-description">{event.description || "No description provided."}</p>
                <div className="timeline-details">
                  <span>Case ID: {event.case}</span>
                  <span>Evidence ID: {event.evidence || "Not linked"}</span>
                  <span>Source: {event.source || "Not specified"}</span>
                </div>
                <div className="timeline-actions">
                  <button type="button" className="clear-filter-button" onClick={() => setSelectedEvent(event)}>Details</button>
                  {user?.role !== "viewer" && <button type="button" className="clear-filter-button" onClick={() => openEdit(event)}>Edit</button>}
                  {user?.role !== "viewer" && <button type="button" className="delete-button" onClick={() => handleDelete(event)}>Delete</button>}
                </div>
              </div>
            </div>
          )) : <p>No timeline events match the selected filters.</p>}
        </div>
      )}

      {selectedEvent && (
        <div className="evidence-modal-backdrop" role="presentation" onClick={() => setSelectedEvent(null)}>
          <div className="evidence-modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="section-header"><h2>Event Details</h2><button type="button" className="clear-filter-button" onClick={() => setSelectedEvent(null)}>Close</button></div>
            <dl className="evidence-details">
              <dt>Title</dt><dd>{selectedEvent.title}</dd>
              <dt>Category</dt><dd>{categoryLabel(selectedEvent.category)}</dd>
              <dt>Date and time</dt><dd>{new Date(selectedEvent.event_timestamp).toLocaleString()}</dd>
              <dt>Description</dt><dd>{selectedEvent.description || "None"}</dd>
              <dt>Case</dt><dd>{selectedEvent.case}</dd>
              <dt>Evidence</dt><dd>{selectedEvent.evidence || "Not linked"}</dd>
              <dt>Source</dt><dd>{selectedEvent.source || "Not specified"}</dd>
            </dl>
          </div>
        </div>
      )}
    </div>
  );
}



// ==============================
// MAIN APPLICATION
// ==============================

function LoginPage({ onLogin }) {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await ensureCsrfCookie();
      const response = await API.post("auth/login/", { username, password });
      onLogin(response.data.user);
      navigate("/", { replace: true });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        "Unable to log in. Please check your credentials."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="login-page">
      <form className="login-card" onSubmit={handleSubmit}>
        <h1>TraceVault</h1>
        <p>Sign in to continue</p>
        {error && <div className="error-message">{error}</div>}
        <label htmlFor="username">Username</label>
        <input
          id="username"
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          autoComplete="username"
          required
        />
        <label htmlFor="password">Password</label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete="current-password"
          required
        />
        <button type="submit" disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </main>
  );
}

function ReportsPage() {
  const [cases, setCases] = useState([]);
  const [caseId, setCaseId] = useState("");
  const [reportTitle, setReportTitle] = useState("");
  const [investigatorName, setInvestigatorName] = useState("");
  const [periodStart, setPeriodStart] = useState("");
  const [periodEnd, setPeriodEnd] = useState("");
  const [summary, setSummary] = useState("");
  const [findings, setFindings] = useState("");
  const [conclusion, setConclusion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [previewUrl, setPreviewUrl] = useState("");
  const [pdfBlob, setPdfBlob] = useState(null);
  const [filename, setFilename] = useState("tracevault-report.pdf");

  useEffect(() => {
    API.get("cases/")
      .then((response) => setCases(response.data.results || response.data))
      .catch(() => setError("Unable to load accessible cases."));
  }, []);

  useEffect(() => () => {
    if (previewUrl) window.URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  const generate = async (download = false) => {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const response = await API.post("reports/generate/", {
        case: caseId,
        report_title: reportTitle,
        investigator_name: investigatorName,
        period_start: periodStart,
        period_end: periodEnd,
        summary,
        findings,
        conclusion,
      }, { responseType: "blob" });
      const blob = new Blob([response.data], { type: "application/pdf" });
      if (previewUrl) window.URL.revokeObjectURL(previewUrl);
      const url = window.URL.createObjectURL(blob);
      setPreviewUrl(url);
      setPdfBlob(blob);
      const disposition = response.headers["content-disposition"] || "";
      const match = disposition.match(/filename="([^"]+)"/);
      setFilename(match?.[1] || "tracevault-report.pdf");
      setSuccess("Report generated successfully.");
      if (download) {
        const link = document.createElement("a");
        link.href = url;
        link.download = match?.[1] || "tracevault-report.pdf";
        document.body.appendChild(link);
        link.click();
        link.remove();
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to generate report.");
    } finally {
      setLoading(false);
    }
  };

  const downloadGenerated = () => {
    if (!pdfBlob) return;
    const link = document.createElement("a");
    link.href = previewUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  return (
    <div className="page-container">
      <h1>Investigation Reports</h1>
      <p className="page-description">Generate a PDF snapshot for an accessible investigation case.</p>
      {error && <p className="error-message">{error}</p>}
      {success && <p className="success-message">{success}</p>}
      <form className="case-form" onSubmit={(event) => { event.preventDefault(); generate(false); }}>
        <label>Investigation case</label>
        <select value={caseId} onChange={(e) => setCaseId(e.target.value)} required>
          <option value="">Select a case</option>
          {cases.map((item) => <option key={item.id} value={item.id}>{item.case_number} - {item.title}</option>)}
        </select>
        <label>Report title</label>
        <input value={reportTitle} onChange={(e) => setReportTitle(e.target.value)} required />
        <label>Investigator name</label>
        <input value={investigatorName} onChange={(e) => setInvestigatorName(e.target.value)} placeholder="Defaults to the authenticated user" />
        <div className="report-period">
          <label>Reporting period start<input type="date" value={periodStart} onChange={(e) => setPeriodStart(e.target.value)} /></label>
          <label>Reporting period end<input type="date" value={periodEnd} onChange={(e) => setPeriodEnd(e.target.value)} /></label>
        </div>
        <label>Executive summary</label>
        <textarea value={summary} onChange={(e) => setSummary(e.target.value)} />
        <label>Investigator findings</label>
        <textarea value={findings} onChange={(e) => setFindings(e.target.value)} />
        <label>Conclusion</label>
        <textarea value={conclusion} onChange={(e) => setConclusion(e.target.value)} />
        <div className="timeline-actions">
          <button type="submit" className="create-button" disabled={loading || !caseId || !reportTitle}>{loading ? "Generating..." : "Preview Report"}</button>
          <button type="button" className="clear-filter-button" disabled={loading || !caseId || !reportTitle} onClick={() => generate(true)}>{loading ? "Generating..." : "Generate & Download PDF"}</button>
        </div>
      </form>
      {previewUrl && (
        <div className="report-preview">
          <div className="section-header"><h2>PDF Preview</h2><button type="button" className="clear-filter-button" onClick={downloadGenerated}>Download PDF</button></div>
          <iframe title="Investigation report preview" src={previewUrl} />
        </div>
      )}
    </div>
  );
}

function AuditPage() {
  const [logs, setLogs] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    username: "", action: "", category: "", outcome: "",
    case: "", evidence: "", start_date: "", end_date: "", search: "",
  });
  const [stats, setStats] = useState({});
  const [selected, setSelected] = useState(null);
  const [chainStatus, setChainStatus] = useState(null);

  const activeParams = () => Object.fromEntries(
    Object.entries(filters).filter(([, value]) => value).concat([["page", page]])
  );

  const fetchLogs = async () => {
    try {
      const params = activeParams();
      const [logsResponse, statsResponse] = await Promise.all([
        API.get("audit/", { params }),
        API.get("audit/stats/", { params: Object.fromEntries(Object.entries(params).filter(([key]) => key !== "page")) }),
      ]);
      setLogs(logsResponse.data.results || logsResponse.data);
      setCount(logsResponse.data.count ?? (logsResponse.data.results || logsResponse.data).length);
      setStats(statsResponse.data);
      setError("");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load audit logs.");
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [page, filters]);

  const setFilter = (name, value) => {
    setPage(1);
    setFilters((previous) => ({ ...previous, [name]: value }));
  };

  const clearFilters = () => {
    setPage(1);
    setFilters({ username: "", action: "", category: "", outcome: "", case: "", evidence: "", start_date: "", end_date: "", search: "" });
  };

  const exportCsv = async () => {
    const params = Object.fromEntries(Object.entries(filters).filter(([, value]) => value));
    const response = await API.get("audit/export/", { params, responseType: "blob" });
    const url = window.URL.createObjectURL(response.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = "tracevault-audit.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  };

  const verifyChain = async () => {
    const response = await API.get("audit/verify_chain/");
    setChainStatus(response.data);
  };

  return (
    <div className="page-container">
      <h1>Audit Logs</h1>
      <div className="audit-stats">
        <div className="stat-card"><h3>Total events</h3><h2>{stats.total ?? count}</h2></div>
        <div className="stat-card"><h3>Successful</h3><h2>{stats.successful ?? 0}</h2></div>
        <div className="stat-card"><h3>Failed</h3><h2>{stats.failed ?? 0}</h2></div>
        <div className="stat-card"><h3>Evidence</h3><h2>{stats.evidence ?? 0}</h2></div>
        <div className="stat-card"><h3>Cases</h3><h2>{stats.case ?? 0}</h2></div>
        <div className="stat-card"><h3>Timeline</h3><h2>{stats.timeline ?? 0}</h2></div>
      </div>
      <div className="case-filters audit-filters">
        <label>Search<input value={filters.search} onChange={(e) => setFilter("search", e.target.value)} /></label>
        <label>Username<input value={filters.username} onChange={(e) => setFilter("username", e.target.value)} /></label>
        <label>Action<input value={filters.action} onChange={(e) => setFilter("action", e.target.value)} /></label>
        <label>Category<select value={filters.category} onChange={(e) => setFilter("category", e.target.value)}>
          <option value="">All Categories</option><option value="case">Case</option><option value="evidence">Evidence</option><option value="timeline">Timeline</option><option value="auth">Authentication</option>
        </select></label>
        <label>Outcome<input value={filters.outcome} onChange={(e) => setFilter("outcome", e.target.value)} /></label>
        <label>Start date<input type="date" value={filters.start_date} onChange={(e) => setFilter("start_date", e.target.value)} /></label>
        <label>End date<input type="date" value={filters.end_date} onChange={(e) => setFilter("end_date", e.target.value)} /></label>
        <button type="button" className="clear-filter-button" onClick={clearFilters}>Clear Filters</button>
        <button type="button" className="clear-filter-button" onClick={exportCsv}>Export CSV</button>
        <button type="button" className="clear-filter-button" onClick={verifyChain}>Verify chain</button>
      </div>
      {chainStatus && <p className={chainStatus.valid ? "success-message" : "error-message"}>{chainStatus.valid ? "Audit chain verified." : `Audit chain issues detected: ${chainStatus.altered_record_ids.join(", ")}`}</p>}
      {error && <p className="error-message">{error}</p>}
      <div className="table-container">
        <table className="data-table">
          <thead><tr><th>Action</th><th>User</th><th>Timestamp</th><th>Outcome</th><th>Activity</th><th>References</th><th></th></tr></thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td>{log.action}</td><td>{log.username || "System"}</td>
                <td>{new Date(log.timestamp).toLocaleString()}</td><td>{log.outcome || "—"}</td>
                <td>{log.description}</td>
                <td>{[log.case_number && `Case ${log.case_number}`, log.evidence_title && `Evidence ${log.evidence_title}`, log.timeline_title && `Timeline ${log.timeline_title}`].filter(Boolean).join(", ") || "—"}</td>
                <td><button type="button" className="clear-filter-button" onClick={() => setSelected(log)}>Details</button></td>
              </tr>
            ))}
            {logs.length === 0 && <tr><td colSpan="7">No audit records match the selected filters.</td></tr>}
          </tbody>
        </table>
      </div>
      <div className="section-header">
        <button type="button" className="clear-filter-button" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
        <span>Page {page}</span>
        <button type="button" className="clear-filter-button" disabled={page * 25 >= count} onClick={() => setPage((p) => p + 1)}>Next</button>
      </div>
      {selected && (
        <div className="evidence-modal-backdrop" role="presentation" onClick={() => setSelected(null)}>
          <div className="evidence-modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="section-header"><h2>Audit Record Details</h2><button type="button" className="clear-filter-button" onClick={() => setSelected(null)}>Close</button></div>
            <dl className="evidence-details">
              <dt>Action</dt><dd>{selected.action}</dd><dt>User</dt><dd>{selected.username || "System"}</dd>
              <dt>Timestamp</dt><dd>{new Date(selected.timestamp).toLocaleString()}</dd><dt>Outcome</dt><dd>{selected.outcome || "—"}</dd>
              <dt>Description</dt><dd>{selected.description}</dd><dt>Metadata</dt><dd><pre>{JSON.stringify(selected.details, null, 2)}</pre></dd>
            </dl>
          </div>
        </div>
      )}
    </div>
  );
}

function UserManagementPage({ user }) {
  const [users, setUsers] = useState([]);
  const [cases, setCases] = useState([]);
  const [selectedCase, setSelectedCase] = useState("");
  const [assignments, setAssignments] = useState({ investigator_users: [], viewer_users: [] });
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [form, setForm] = useState({ username: "", email: "", password: "", role: "viewer", is_active: true });

  const loadUsers = async () => {
    const response = await API.get("users/");
    setUsers(response.data);
  };

  useEffect(() => {
    Promise.all([API.get("users/"), API.get("cases/")])
      .then(([usersResponse, casesResponse]) => {
        setUsers(usersResponse.data);
        setCases(casesResponse.data.results || casesResponse.data);
      })
      .catch(() => setError("Unable to load user management data."));
  }, []);

  useEffect(() => {
    if (!selectedCase) {
      setAssignments({ investigator_users: [], viewer_users: [] });
      return;
    }
    API.get(`cases/${selectedCase}/assignments/`)
      .then((response) => setAssignments(response.data))
      .catch(() => setError("Unable to load case assignments."));
  }, [selectedCase]);

  const createUser = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    try {
      await API.post("users/", form);
      setForm({ username: "", email: "", password: "", role: "viewer", is_active: true });
      await loadUsers();
      setSuccess("User created successfully.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to create user.");
    }
  };

  const updateUser = async (id, changes) => {
    setError("");
    try {
      await API.patch(`users/${id}/`, changes);
      await loadUsers();
      setSuccess("User updated successfully.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update user.");
    }
  };

  const resetPassword = async (item) => {
    const password = window.prompt(`Enter a new password for ${item.username}`);
    if (!password) return;
    await updateUser(item.id, { password });
  };

  const toggleAssignment = (field, userId) => {
    setAssignments((previous) => ({
      investigator_users: field === "investigator_users"
        ? (previous.investigator_users.includes(userId) ? previous.investigator_users.filter((id) => id !== userId) : [...previous.investigator_users, userId])
        : previous.investigator_users.filter((id) => id !== userId),
      viewer_users: field === "viewer_users"
        ? (previous.viewer_users.includes(userId) ? previous.viewer_users.filter((id) => id !== userId) : [...previous.viewer_users, userId])
        : previous.viewer_users.filter((id) => id !== userId),
    }));
  };

  const saveAssignments = async () => {
    setError("");
    try {
      await API.put(`cases/${selectedCase}/assignments/`, assignments);
      setSuccess("Case assignments updated.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update assignments.");
    }
  };

  return (
    <div className="page-container">
      <h1>User Management</h1>
      {error && <p className="error-message">{error}</p>}
      {success && <p className="success-message">{success}</p>}
      <form className="case-form" onSubmit={createUser}>
        <h2>Create User</h2>
        <label>Username<input value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} required /></label>
        <label>Email<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
        <label>Password<input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required /></label>
        <label>Role<select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}><option value="viewer">Viewer</option><option value="investigator">Investigator</option>{user.is_superuser && <option value="admin">Admin</option>}</select></label>
        <button className="create-button" type="submit">Create User</button>
      </form>

      <div className="table-container">
        <table className="data-table">
          <thead><tr><th>Username</th><th>Email</th><th>Role</th><th>Status</th></tr></thead>
          <tbody>
            {users.map((item) => (
              <tr key={item.id}>
                <td>{item.username}</td>
                <td>{item.email || "—"}</td>
                <td>
                  <select
                    value={item.role}
                    disabled={item.id === user.id}
                    onChange={(e) => updateUser(item.id, { role: e.target.value })}
                  >
                    <option value="viewer">Viewer</option>
                    <option value="investigator">Investigator</option>
                    <option value="admin">Admin</option>
                  </select>
                </td>
                <td>
                  <button
                    type="button"
                    className="clear-filter-button"
                    disabled={item.id === user.id}
                    onClick={() => updateUser(item.id, { is_active: !item.is_active })}
                  >
                    {item.is_active ? "Deactivate" : "Activate"}
                  </button>
                  <button type="button" className="clear-filter-button" onClick={() => resetPassword(item)}>Reset Password</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="case-form">
        <h2>Case Assignments</h2>
        <label>Case
          <select value={selectedCase} onChange={(e) => setSelectedCase(e.target.value)}>
            <option value="">Select a case</option>
            {cases.map((item) => <option key={item.id} value={item.id}>{item.case_number} - {item.title}</option>)}
          </select>
        </label>
        {selectedCase && (
          <>
            <div className="assignment-columns">
              {["investigator_users", "viewer_users"].map((field) => (
                <div key={field}>
                  <h3>{field === "investigator_users" ? "Investigators" : "Viewers"}</h3>
                  {users.filter((item) => item.role === (field === "investigator_users" ? "investigator" : "viewer")).map((item) => (
                    <label className="assignment-option" key={item.id}>
                      <input
                        type="checkbox"
                        checked={assignments[field].includes(item.id)}
                        onChange={() => toggleAssignment(field, item.id)}
                      />
                      {item.username}
                    </label>
                  ))}
                </div>
              ))}
            </div>
            <button type="button" className="create-button" onClick={saveAssignments}>Save Assignments</button>
          </>
        )}
      </div>
    </div>
  );
}

function ProtectedLayout({ user, onLogout }) {
  const navigate = useNavigate();
  const [permissionMessage, setPermissionMessage] = useState("");

  useEffect(() => {
    const handleForbidden = () => setPermissionMessage("Permission denied: this action is not available for your role.");
    window.addEventListener("tracevault:forbidden", handleForbidden);
    return () => window.removeEventListener("tracevault:forbidden", handleForbidden);
  }, []);

  const logout = async () => {
    try {
      await ensureCsrfCookie();
      await API.post("auth/logout/");
    } finally {
      onLogout();
      navigate("/login", { replace: true });
    }
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>TraceVault</h2>
        <p>Digital Evidence Platform</p>
        <nav>
          <NavLink to="/">Dashboard</NavLink>
          <NavLink to="/cases">Cases</NavLink>
          <NavLink to="/evidence">Evidence</NavLink>
          <NavLink to="/timeline">Timeline</NavLink>
          {user.role !== "viewer" && <NavLink to="/reports">Investigation Reports</NavLink>}
          <NavLink to="/audit">Audit Logs</NavLink>
          {user.role === "admin" && <NavLink to="/users">User Management</NavLink>}
        </nav>
        <div className="sidebar-user">
          <span>{user?.username}</span>
          <span className="role-badge">{user?.role}</span>
          <button type="button" onClick={logout}>Logout</button>
        </div>
      </aside>
      <main className="main-content">
        {permissionMessage && <p className="error-message">{permissionMessage}</p>}
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/cases" element={<CasesPage user={user} />} />
          <Route path="/evidence" element={<EvidencePage user={user} />} />
          <Route path="/timeline" element={<TimelinePage user={user} />} />
          {user.role !== "viewer" && <Route path="/reports" element={<ReportsPage />} />}
          <Route path="/audit" element={<AuditPage />} />
          {user.role === "admin" && <Route path="/users" element={<UserManagementPage user={user} />} />}
        </Routes>
      </main>
    </div>
  );
}

function ProtectedRoute({ user, loading, children }) {
  if (loading) return <main className="login-page"><p>Loading...</p></main>;
  return user ? children : <Navigate to="/login" replace />;
}

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const checkAuthentication = async () => {
      try {
        await ensureCsrfCookie();
        const response = await API.get("auth/me/");
        setUser(response.data);
      } catch {
        setUser(null);
      } finally {
        setLoading(false);
      }
    };
    checkAuthentication();
    const handleUnauthenticated = () => setUser(null);
    window.addEventListener("tracevault:unauthenticated", handleUnauthenticated);
    return () => window.removeEventListener("tracevault:unauthenticated", handleUnauthenticated);
  }, []);

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/login"
          element={
            loading ? (
              <main className="login-page"><p>Loading...</p></main>
            ) : user ? (
              <Navigate to="/" replace />
            ) : (
              <LoginPage onLogin={setUser} />
            )
          }
        />
        <Route
          path="/*"
          element={
            <ProtectedRoute user={user} loading={loading}>
              <ProtectedLayout user={user} onLogout={() => setUser(null)} />
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;

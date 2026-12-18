
import { useState } from "react";

import {
    Box,
    Button,
    TextField,
    Typography,
    Paper,
    Checkbox,
    FormControlLabel,
    InputAdornment,
    IconButton,
} from "@mui/material";

import Visibility from "@mui/icons-material/Visibility";
import VisibilityOff from "@mui/icons-material/VisibilityOff";
import TrendingUpIcon from "@mui/icons-material/TrendingUp";
import { useNavigate } from "react-router-dom";
function Login() {
    const navigate = useNavigate();
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);


    const handleLogin = async () => {
        setError("");

        if (!username || !password) {
            setError("Please enter username and password.");
            return;
        }

        try {
            setLoading(true);

            const response = await fetch(
                "http://127.0.0.1:8000/api/auth/login/",
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        username: username,
                        password: password,
                    }),
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || "Invalid username or password."
                );
            }

            localStorage.setItem("token", data.token);
            localStorage.setItem("user", JSON.stringify(data.user));

            localStorage.setItem("token", data.token);
            localStorage.setItem("user", JSON.stringify(data.user));

            navigate("/dashboard");
            console.log("Logged in user:", data.user);

        } catch (error) {
            setError(error.message);
        } finally {
            setLoading(false);
        }
    };


    return (
        <Box
            sx={{
                minHeight: "100vh",
                display: "flex",
                backgroundColor: "#f8fafc",
            }}
        >
            {/* Left Side - Branding */}
            <Box
                sx={{
                    width: "50%",
                    background: "linear-gradient(135deg, #172554, #1e40af)",
                    color: "white",
                    display: { xs: "none", md: "flex" },
                    flexDirection: "column",
                    justifyContent: "center",
                    alignItems: "center",
                    padding: 6,
                }}
            >
                <Box sx={{ maxWidth: 430 }}>
                    <Box sx={{ display: "flex", alignItems: "center", gap: 1, mb: 8 }}>
                        <TrendingUpIcon sx={{ fontSize: 40 }} />
                        <Typography variant="h4" fontWeight="bold">
                            SalesFlow
                        </Typography>
                    </Box>

                    <Typography variant="h3" fontWeight="bold" sx={{ mb: 3 }}>
                        Manage your sales.
                        <br />
                        Grow your business.
                    </Typography>

                    <Typography
                        variant="h6"
                        sx={{ color: "#cbd5e1", fontWeight: 400, lineHeight: 1.7 }}
                    >
                        One platform to manage customers, track leads,
                        organize your team and grow your business.
                    </Typography>

                    <Box
                        sx={{
                            mt: 6,
                            p: 3,
                            borderRadius: 3,
                            backgroundColor: "rgba(255,255,255,0.1)",
                        }}
                    >
                        <Typography variant="h6">
                            "Build better customer relationships."
                        </Typography>
                        <Typography sx={{ color: "#cbd5e1", mt: 1 }}>
                            Your sales journey starts here.
                        </Typography>
                    </Box>
                </Box>
            </Box>

            {/* Right Side - Login Form */}
            <Box
                sx={{
                    width: { xs: "100%", md: "50%" },
                    display: "flex",
                    justifyContent: "center",
                    alignItems: "center",
                    padding: 3,
                }}
            >
                <Paper
                    elevation={0}
                    sx={{
                        width: "100%",
                        maxWidth: 430,
                        padding: { xs: 2, sm: 4 },
                        backgroundColor: "transparent",
                    }}
                >
                    <Typography
                        variant="h4"
                        fontWeight="bold"
                        color="#172554"
                        sx={{ mb: 1 }}
                    >
                        Welcome back!
                    </Typography>

                    <Typography color="text.secondary" sx={{ mb: 4 }}>
                        Please enter your details to sign in.
                    </Typography>

                    <Typography fontWeight="600" sx={{ mb: 1 }}>
                        Username
                    </Typography>

                    <TextField
                        fullWidth
                        placeholder="Enter your username"
                        value={username}
                        onChange={(event) => setUsername(event.target.value)}
                        sx={{ mb: 3 }}
                    />

                    <Typography fontWeight="600" sx={{ mb: 1 }}>
                        Password
                    </Typography>

                    <TextField
                        fullWidth
                        placeholder="Enter your password"
                        type={showPassword ? "text" : "password"}
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        slotProps={{
                            input: {
                                endAdornment: (
                                    <InputAdornment position="end">
                                        <IconButton
                                            onClick={() => setShowPassword(!showPassword)}
                                            edge="end"
                                        >
                                            {showPassword ? <VisibilityOff /> : <Visibility />}
                                        </IconButton>
                                    </InputAdornment>
                                ),
                            },
                        }}
                        sx={{ mb: 2 }}
                    />

                    <Box
                        sx={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            mb: 3,
                        }}
                    >
                        <FormControlLabel
                            control={<Checkbox />}
                            label="Remember me"
                        />

                        <Typography
                            sx={{
                                color: "#2563eb",
                                cursor: "pointer",
                                fontWeight: 600,
                            }}
                        >
                            Forgot password?
                        </Typography>
                    </Box>

                    <Button
                        fullWidth
                        variant="contained"
                        size="large"
                        onClick={handleLogin}
                        disabled={loading}
                    >
                        {loading ? "Signing in..." : "Sign In"}
                    </Button>
                    {/* Sign In button removed as it's now handled above */}
                    {error && (
                        <Typography color="error" sx={{ mt: 2 }}>
                            {error}
                        </Typography>
                    )}

                    <Typography
                        sx={{ mt: 4, color: "text.secondary", textAlign: "center" }}
                    >
                        Don't have an account?{" "}
                        <Box
                            component="span"
                            sx={{ color: "#2563eb", fontWeight: "bold", cursor: "pointer" }}
                        >
                            Register
                        </Box>
                    </Typography>
                </Paper>
            </Box>
        </Box>
    );
}

export default Login;
